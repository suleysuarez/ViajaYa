"""Proveedor de respuestas basado en reglas para el modo básico del asistente.

Autor: Suley.
Modificado por: Suley.
Tarea: Responder precios y salidas por destino sin depender del modelo.
"""

import asyncio
import re
import unicodedata
from collections.abc import AsyncIterator
from datetime import timedelta

from sqlalchemy.engine import Connection

from app.core import tiempo
from app.services.asistente.tool_runner import execute

_PATRON_FECHA = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_PATRON_RUTA = re.compile(
    r"(?:de|desde)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)\s+"
    r"(?:a|hasta|hacia)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)(?:\s+el\s+\d{4}-\d{2}-\d{2}|[?.!,]|$)",
    re.IGNORECASE,
)
_PATRON_DESTINO = re.compile(
    r"\b(?:a|hacia|para)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:\s+[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+){0,3})",
    re.IGNORECASE,
)

# Palabras que nunca forman parte de una ciudad y que suelen acompañar la
# pregunta ("viajes de mañana a Cúcuta", "precio a Bucaramanga").
_PALABRAS_NO_CIUDAD = frozenset(
    {
        "de", "del", "la", "el", "los", "las", "un", "una", "unos", "unas",
        "para", "por", "en", "con", "y", "e", "o", "u", "mi", "mis",
        "hoy", "manana", "pasado", "proximo", "proxima", "este", "esta",
        "estos", "estas", "tarde", "noche", "madrugada", "dia", "semana",
        "viaje", "viajes", "salida", "salidas", "bus", "buses", "silla",
        "sillas", "tiquete", "tiquetes", "boleto", "boletos", "precio",
        "precios", "tarifa", "tarifas", "valor", "valores", "costo",
        "costos", "cuanto", "cuanta", "cuesta", "cuestan", "vale", "sale",
        "salen", "ir", "viajar", "llegar", "disponible", "disponibles",
        "libre", "libres", "quiero", "necesito", "busco", "quisiera",
    }
)

_PALABRAS_TIEMPO = frozenset(
    {"hoy", "manana", "pasado", "proximo", "proxima", "este", "esta", "tarde", "noche", "madrugada"}
)


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return sin_tildes.lower().strip()


def _limpiar_destino(texto: str) -> str | None:
    """Toma las primeras palabras de un destino y corta en términos genéricos."""
    palabras: list[str] = []
    for palabra in texto.split():
        if _normalizar(palabra) in _PALABRAS_NO_CIUDAD:
            break
        palabras.append(palabra.strip(".,;:¿?¡!"))
        if len(palabras) == 3:
            break
    limpio = " ".join(p for p in palabras if p).strip()
    return limpio or None


def _fecha_relativa(mensaje: str) -> str | None:
    """Traduce fechas ISO y expresiones simples («hoy», «mañana») a AAAA-MM-DD."""
    exacta = _PATRON_FECHA.search(mensaje)
    if exacta:
        return exacta.group(1)
    normalizado = _normalizar(mensaje)
    hoy = tiempo.ahora().date()
    if "pasado manana" in normalizado:
        return (hoy + timedelta(days=2)).isoformat()
    if re.search(r"\bmanana\b", normalizado):
        return (hoy + timedelta(days=1)).isoformat()
    if re.search(r"\bhoy\b", normalizado):
        return hoy.isoformat()
    return None


def _pide_precio(normalizado: str) -> bool:
    return any(
        frase in normalizado
        for frase in (
            "precio", "cuanto cuesta", "cuanto vale", "cuanto sale",
            "tarifa", "valor", "costo", "cuanto esta",
        )
    )


def _pesos(valor: object) -> str:
    try:
        numero = float(valor)
    except (TypeError, ValueError):
        return "precio no disponible"
    return "$" + f"{numero:,.0f}".replace(",", ".")


def debe_usar_reglas(mensaje: str) -> bool:
    """Prioriza datos de cartelera para preguntas directas de precios y salidas."""
    normalizado = _normalizar(mensaje)
    pregunta_de_ruta = any(
        termino in normalizado
        for termino in (
            "precio", "cuanto cuesta", "cuanto vale", "cuanto sale",
            "tarifa", "valor", "costo", "viaje", "salida", "ruta",
            "horario",
        )
    )
    return pregunta_de_ruta and bool(
        _PATRON_DESTINO.search(mensaje) or _PATRON_RUTA.search(mensaje)
    )


class RulesService:
    """Responde consultas frecuentes usando únicamente herramientas locales de solo lectura."""

    @staticmethod
    def debe_usar_reglas(mensaje: str) -> bool:
        """Prioriza datos de cartelera para preguntas directas de precios y salidas."""
        return debe_usar_reglas(mensaje)

    async def stream(
        self,
        mensaje: str,
        db: Connection,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Emite eventos SSE equivalentes a los de GeminiService en modo básico."""
        normalizado = _normalizar(mensaje)
        herramienta: str | None = None
        args: dict = {}
        viajes_relacionados: list[dict] = []
        pide_precio = _pide_precio(normalizado)

        if any(p in normalizado for p in ("cancel", "reembols", "devoluc", "politica")):
            herramienta = "get_cancellation_policy"
        elif any(p in normalizado for p in ("pago", "pagar", "tarjeta", "pse", "metodo")):
            herramienta = "get_payment_methods"
        elif any(p in normalizado for p in ("mis viajes", "proximo", "tiquete", "boleto")):
            if id_usuario is None:
                respuesta = (
                    "Estoy en modo básico. Para consultar tus viajes o tiquetes personales, "
                    "por favor inicia sesión en ViajaYa."
                )
                yield {"tipo": "token", "texto": respuesta}
                yield {"tipo": "fin", "respuesta": respuesta}
                return
            es_tiquete = "tiquete" in normalizado or "boleto" in normalizado
            herramienta = "get_ticket_details" if es_tiquete else "get_upcoming_trips"
            if herramienta == "get_upcoming_trips":
                args = {"limite": 5}
        else:
            origen: str | None = None
            destino: str | None = None
            coincidencia = _PATRON_RUTA.search(mensaje)
            if coincidencia:
                candidato = coincidencia.group(1).strip()
                if _normalizar(candidato) not in _PALABRAS_TIEMPO:
                    origen = candidato
                destino = _limpiar_destino(coincidencia.group(2))
            if destino is None:
                suelta = _PATRON_DESTINO.search(mensaje)
                if suelta:
                    destino = _limpiar_destino(suelta.group(1))
            if destino:
                args = {"destino": destino}
                if origen:
                    args["origen"] = origen
                fecha = _fecha_relativa(mensaje)
                if fecha:
                    args["fecha"] = fecha
                herramienta = "search_routes"

        if herramienta is not None:
            resultado = await asyncio.to_thread(
                execute, herramienta, args, db, id_usuario
            )
            datos = resultado.get("datos")
            if (
                herramienta == "search_routes"
                and resultado.get("ok")
                and isinstance(datos, dict)
                and isinstance(datos.get("viajes"), list)
            ):
                viajes_relacionados = datos["viajes"][:5]
            yield {
                "tipo": "herramienta",
                "nombre": herramienta,
                "estado": "ok" if resultado["ok"] else "error",
            }
            respuesta = self._formatear(
                herramienta,
                resultado,
                pide_precio=pide_precio,
                solo_destino=bool(args.get("destino") and not args.get("origen")),
            )
        else:
            respuesta = (
                "Estoy en modo básico. Puedo ayudarte con rutas y precios (por ejemplo: "
                "'salidas de Pamplona a Cúcuta' o 'precio a Bucaramanga'), la política "
                "de cancelación y los métodos de pago"
                + (
                    ", además de tus próximos viajes y tiquetes."
                    if id_usuario is not None
                    else ". Inicia sesión para consultar tus viajes o tiquetes."
                )
            )

        yield {"tipo": "token", "texto": respuesta}
        yield {
            "tipo": "fin",
            "respuesta": respuesta,
            "viajes_relacionados": viajes_relacionados,
        }

    @staticmethod
    def _formatear(
        herramienta: str,
        resultado: dict,
        pide_precio: bool = False,
        solo_destino: bool = False,
    ) -> str:
        if not resultado.get("ok"):
            return resultado.get("error") or "No pude consultar esa información en modo básico."
        datos = resultado.get("datos")

        if herramienta == "get_cancellation_policy":
            reglas = datos.get("reglas", [])
            lineas = [
                f"- {r['anticipacion']}: {r['porcentaje_reembolso']}% de reembolso"
                for r in reglas
            ]
            return (
                "Política de cancelación (modo básico):\n"
                + "\n".join(lineas)
                + f"\n{datos.get('nota', '')}"
            )

        if herramienta == "get_payment_methods":
            metodos = ", ".join(datos.get("metodos", []))
            return f"Métodos de pago disponibles (modo básico): {metodos}. {datos.get('nota', '')}"

        if herramienta == "search_routes":
            return RulesService._formatear_rutas(
                datos, pide_precio=pide_precio, solo_destino=solo_destino
            )

        if herramienta == "get_upcoming_trips":
            if not datos:
                return "No tienes viajes próximos activos registrados."
            lineas = [
                f"- {v.get('origen')} → {v.get('destino')} "
                f"({v.get('salida')}) · {v.get('estado_viaje')}"
                for v in datos[:5]
            ]
            return "Tus próximos viajes (modo básico):\n" + "\n".join(lineas)

        if herramienta == "get_ticket_details":
            if not datos:
                return "No encontré tiquetes asociados a tu cuenta."
            lineas = [
                f"- Tiquete {t.get('codigo')}: "
                f"{t.get('origen')} → {t.get('destino')} · {t.get('estado')}"
                for t in datos[:5]
            ]
            return "Tus tiquetes recientes (modo básico):\n" + "\n".join(lineas)

        return "Consulta completada en modo básico."

    @staticmethod
    def _formatear_rutas(datos: dict, pide_precio: bool, solo_destino: bool) -> str:
        viajes = datos.get("viajes", [])
        origen = datos.get("origen")
        destino = datos.get("destino") or "tu destino"
        fecha = datos.get("fecha")

        if not viajes:
            if solo_destino:
                mensaje = f"No encontré salidas disponibles hacia {destino} en este momento."
                if fecha:
                    mensaje += f" No hay viajes programados para {fecha}."
                return mensaje + " Dime desde qué ciudad viajas para buscar más opciones."
            if fecha:
                return (
                    f"No encontré salidas de {origen} a {destino} para {fecha}. "
                    "Revisa la cartelera para otras fechas."
                )
            return (
                f"No encontré salidas disponibles de {origen} a {destino} en este momento. "
                "Revisa la cartelera para más fechas."
            )

        if pide_precio:
            return RulesService._formatear_precios(viajes, origen, destino)
        return RulesService._formatear_salidas(viajes, origen, destino)

    @staticmethod
    def _formatear_precios(viajes: list[dict], origen: str | None, destino: str) -> str:
        if origen:
            precios = [v.get("precio") for v in viajes if v.get("precio") is not None]
            if not precios:
                return f"No tengo un precio disponible de {origen} a {destino} en este momento."
            minimo = min(precios)
            lineas = [
                f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
                f"{_pesos(v.get('precio'))} · {v.get('sillas_disponibles', '?')} sillas libres"
                for v in viajes[:3]
            ]
            return (
                f"El precio de {origen} a {destino} es desde {_pesos(minimo)} "
                f"(modo básico).\nPróximas salidas:\n" + "\n".join(lineas)
            )

        # Sin origen: precio «desde» por cada ruta que llega al destino.
        por_origen: dict[str, float] = {}
        for viaje in viajes:
            ciudad = viaje.get("origen")
            precio = viaje.get("precio")
            if not ciudad or precio is None:
                continue
            try:
                valor = float(precio)
            except (TypeError, ValueError):
                continue
            if ciudad not in por_origen or valor < por_origen[ciudad]:
                por_origen[ciudad] = valor
        if not por_origen:
            return (
                f"No tengo precios disponibles hacia {destino} en este momento. "
                "Dime desde qué ciudad viajas y te ayudo a buscar."
            )
        lineas = [
            f"- {ciudad} → {destino} desde {_pesos(precio)}"
            for ciudad, precio in sorted(por_origen.items(), key=lambda item: item[1])
        ]
        return (
            f"Precios hacia {destino} (modo básico):\n"
            + "\n".join(lineas)
            + "\nDime desde qué ciudad viajas para darte el precio exacto de tu ruta."
        )

    @staticmethod
    def _formatear_salidas(viajes: list[dict], origen: str | None, destino: str) -> str:
        if origen:
            lineas = [
                f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
                f"${v.get('precio')} · {v.get('sillas_disponibles', '?')} sillas libres"
                for v in viajes[:5]
            ]
            return (
                f"Salidas de {origen} a {destino} (modo básico):\n" + "\n".join(lineas)
            )
        lineas = [
            f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
            f"{v.get('origen')} → {destino} · {_pesos(v.get('precio'))} · "
            f"{v.get('sillas_disponibles', '?')} sillas libres"
            for v in viajes[:5]
        ]
        return (
            f"Salidas hacia {destino} (modo básico):\n"
            + "\n".join(lineas)
            + "\nDime desde qué ciudad viajas para filtrar tu ruta."
        )
