"""Proveedor de respuestas basado en reglas para el modo básico del asistente.

Autor: Suley.
Modificado por: Suley.
Tarea: Responder precios y salidas por destino sin depender del modelo.
"""

import asyncio
import re
import unicodedata
from collections.abc import AsyncIterator
from datetime import date, timedelta
from typing import Any

from sqlalchemy.engine import Connection

from app.core import tiempo
from app.services.asistente.tool_runner import execute

_PATRON_FECHA = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_PATRON_REFERENCIA_COMPRA = re.compile(r"\b(?:REF\.?\s*)?CMP-\d{1,12}\b", re.IGNORECASE)
_PATRON_RUTA = re.compile(
    r"(?:de|desde)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)\s+"
    r"(?:a|hasta|hacia)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)(?:\s+el\s+\d{4}-\d{2}-\d{2}|[?.!,]|$)",
    re.IGNORECASE,
)
_PATRON_DESTINO = re.compile(
    r"\b(?:a|hacia|para)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:\s+[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+){0,3})",
    re.IGNORECASE,
)
_PATRON_ORIGEN = re.compile(
    r"\b(?:desde|saliendo de|salgo de|viajo desde|parto de)\s+"
    r"([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)(?:\s+(?:a|hacia|hasta)\b|[?.!,]|$)",
    re.IGNORECASE,
)
_PATRON_FECHA_TEXTO = re.compile(
    r"\b(?:el\s+)?(\d{1,2})\s+de\s+([a-záéíóúüñ]+)(?:\s+de\s+(\d{4}))?\b",
    re.IGNORECASE,
)
_PATRON_FECHA_CORTA = re.compile(
    r"\b(?:el\s+)?(\d{1,2})\s+([a-záéíóúüñ]{3,})\b",
    re.IGNORECASE,
)
_MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}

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
        "ciudad", "ciudades", "que", "cual", "cuales", "hacia", "hasta",
        "desde", "fecha", "dias", "semanas", "enero", "febrero", "marzo",
        "abril", "mayo", "junio", "julio", "agosto", "septiembre",
        "setiembre", "octubre", "noviembre", "diciembre",
    }
)

_PALABRAS_TIEMPO = frozenset(
    {"hoy", "manana", "pasado", "proximo", "proxima", "este", "esta", "tarde", "noche", "madrugada"}
)

# Saludos y fórmulas sociales que nunca deben interpretarse como una ciudad.
_PALABRAS_SOCIALES = frozenset(
    {
        "hola", "buenas", "buenos", "dias", "tardes", "noches", "hey",
        "saludos", "gracias", "adios", "chao", "si", "no", "ok", "dale",
        "listo", "claro", "perfecto", "bueno", "tal", "estas", "eres",
        "puedes", "ayuda", "ayudame", "sabes", "tienes", "hay", "favor",
        "como", "cuando", "donde", "quien",
    }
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


def _fecha_texto(normalizado: str) -> str | None:
    """Convierte «7 de diciembre» o «7 dic» en una fecha futura AAAA-MM-DD."""
    hoy = tiempo.ahora().date()
    for patron in (_PATRON_FECHA_TEXTO, _PATRON_FECHA_CORTA):
        coincidencia = patron.search(normalizado)
        if not coincidencia:
            continue
        dia = int(coincidencia.group(1))
        mes = _MESES.get(_normalizar(coincidencia.group(2)))
        if mes is None:
            continue
        anio_texto = coincidencia.group(3) if patron is _PATRON_FECHA_TEXTO else None
        anio = int(anio_texto) if anio_texto else hoy.year
        try:
            fecha = date(anio, mes, dia)
        except ValueError:
            continue
        # Sin año explícito, la próxima vez que ocurra esa fecha.
        if anio_texto is None and fecha < hoy:
            try:
                fecha = date(anio + 1, mes, dia)
            except ValueError:
                continue
        return fecha.isoformat()
    return None


def _fecha_relativa(mensaje: str) -> str | None:
    """Traduce fechas ISO, «7 de diciembre» y expresiones como «mañana»."""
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
    return _fecha_texto(normalizado)


def _extraer_de_texto(texto: str) -> tuple[str | None, str | None, str | None]:
    """Extrae origen, destino y fecha de un mensaje o de un turno anterior."""
    origen: str | None = None
    destino: str | None = None
    coincidencia = _PATRON_RUTA.search(texto)
    if coincidencia:
        candidato = coincidencia.group(1).strip()
        if _normalizar(candidato) not in _PALABRAS_TIEMPO:
            origen = _limpiar_destino(candidato)
        destino = _limpiar_destino(coincidencia.group(2))
    else:
        suelta = _PATRON_ORIGEN.search(texto)
        if suelta:
            origen = _limpiar_destino(suelta.group(1))
        suelta = _PATRON_DESTINO.search(texto)
        if suelta:
            destino = _limpiar_destino(suelta.group(1))
    return origen, destino, _fecha_relativa(texto)


def _textos_usuario(historial: list[Any] | None) -> list[str]:
    """Devuelve solo el texto de los turnos del usuario, sin respuestas de tools."""
    textos: list[str] = []
    for item in historial or []:
        rol = item.get("role") if isinstance(item, dict) else getattr(item, "role", None)
        if rol != "user":
            continue
        partes = (
            item.get("parts", [])
            if isinstance(item, dict)
            else getattr(item, "parts", []) or []
        )
        fragmentos: list[str] = []
        for parte in partes:
            if isinstance(parte, dict):
                if parte.get("function_response") is not None:
                    continue
                fragmentos.append(str(parte.get("text") or ""))
            else:
                if getattr(parte, "function_response", None) is not None:
                    continue
                fragmentos.append(str(getattr(parte, "text", "") or ""))
        texto = "".join(fragmentos).strip()
        if texto:
            textos.append(texto)
    return textos


def _contexto_historial(historial: list[Any] | None) -> tuple[str | None, str | None, str | None]:
    """Conserva el último origen, destino y fecha mencionados por el usuario."""
    origen = destino = fecha = None
    for texto in _textos_usuario(historial):
        o, d, f = _extraer_de_texto(texto)
        if o:
            origen = o
        if d:
            destino = d
        if f:
            fecha = f
    return origen, destino, fecha


def _es_ciudad_candidata(mensaje: str) -> bool:
    """Un mensaje corto sin verbos ni fechas puede ser una ciudad de seguimiento."""
    normalizado = _normalizar(mensaje)
    palabras = normalizado.split()
    if not palabras or len(palabras) > 3 or _fecha_relativa(mensaje):
        return False
    if any(
        palabra in _PALABRAS_NO_CIUDAD or palabra in _PALABRAS_SOCIALES
        for palabra in palabras
    ):
        return False
    return _limpiar_destino(mensaje) is not None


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


_MESES_NOMBRE = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def _fecha_legible(valor: object) -> str:
    """Muestra una fecha ISO como «7 de diciembre» cuando es posible."""
    try:
        fecha = date.fromisoformat(str(valor))
    except (TypeError, ValueError):
        return str(valor)
    texto = f"{fecha.day} de {_MESES_NOMBRE[fecha.month - 1]}"
    if fecha.year != tiempo.ahora().date().year:
        texto += f" de {fecha.year}"
    return texto


def debe_usar_reglas(mensaje: str) -> bool:
    """Prioriza datos de cartelera para preguntas directas de precios y salidas."""
    if _PATRON_REFERENCIA_COMPRA.search(mensaje):
        return True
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
        historial: list[Any] | None = None,
    ) -> AsyncIterator[dict]:
        """Emite eventos SSE equivalentes a los de GeminiService en modo básico.

        ``historial`` permite conservar origen, destino y fecha entre turnos,
        por ejemplo cuando el usuario responde solo «Pamplona» después de haber
        preguntado por viajes a Cúcuta.
        """
        normalizado = _normalizar(mensaje)
        herramienta: str | None = None
        args: dict = {}
        alternativas: dict | None = None
        viajes_relacionados: list[dict] = []
        pide_precio = _pide_precio(normalizado)

        referencia = _PATRON_REFERENCIA_COMPRA.search(mensaje)
        if referencia:
            if id_usuario is None:
                respuesta = (
                    "Para consultar esa compra, inicia sesión en ViajaYa. "
                    "Solo puedo mostrar referencias asociadas a tu propia cuenta."
                )
                yield {"tipo": "token", "texto": respuesta}
                yield {"tipo": "fin", "respuesta": respuesta}
                return
            herramienta = "get_purchase_by_reference"
            args = {"referencia": referencia.group(0)}
        elif any(p in normalizado for p in ("cancel", "reembols", "devoluc", "politica")):
            herramienta = "get_cancellation_policy"
        elif any(p in normalizado for p in ("pago", "pagar", "tarjeta", "pse", "metodo")):
            herramienta = "get_payment_methods"
        elif any(p in normalizado for p in ("mis viajes", "proximo", "tiquete", "boleto")):
            if id_usuario is None:
                respuesta = (
                    "Para consultar tus viajes o tiquetes personales necesitas iniciar "
                    "sesión en ViajaYa. En la sección Mis viajes encontrarás esa información."
                )
                yield {"tipo": "token", "texto": respuesta}
                yield {"tipo": "fin", "respuesta": respuesta}
                return
            es_tiquete = "tiquete" in normalizado or "boleto" in normalizado
            herramienta = "get_ticket_details" if es_tiquete else "get_upcoming_trips"
            if herramienta == "get_upcoming_trips":
                args = {"limite": 5}
        else:
            origen, destino, fecha = _extraer_de_texto(mensaje)
            ctx_origen, ctx_destino, ctx_fecha = _contexto_historial(historial)
            palabras = normalizado.split()

            if destino is None and _es_ciudad_candidata(mensaje):
                ciudad = _limpiar_destino(mensaje)
                if ciudad and ctx_destino:
                    # «Pamplona» responde a «¿desde qué ciudad sales?»: es el origen.
                    if _normalizar(ciudad) != _normalizar(ctx_destino):
                        origen = ciudad
                    elif ctx_origen:
                        origen = ctx_origen
                    destino = ctx_destino
                    fecha = fecha or ctx_fecha
                elif ciudad:
                    destino = ciudad

            if not origen and ctx_origen and (
                destino is None or destino == ctx_destino or len(palabras) <= 4
            ):
                origen = ctx_origen
            if not destino and ctx_destino and (
                origen or _es_ciudad_candidata(mensaje) or _fecha_relativa(mensaje)
            ):
                destino = ctx_destino
            if (
                not fecha
                and ctx_fecha
                and destino == ctx_destino
                and len(palabras) <= 6
            ):
                fecha = ctx_fecha

            if destino:
                args = {"destino": destino}
                if origen:
                    args["origen"] = origen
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
                if not viajes_relacionados:
                    alternativas = await self._buscar_alternativas(
                        args, db, id_usuario
                    )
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
                alternativas=alternativas,
            )
        else:
            respuesta = (
                "Estoy en modo básico y puedo ayudarte con rutas, horarios, precios "
                "y sillas disponibles. También te explico la política de cancelación "
                "y los métodos de pago"
                + (
                    ", y consulto tus próximos viajes y tiquetes."
                    if id_usuario is not None
                    else ". Inicia sesión para ver tus viajes o tiquetes."
                )
                + " Cuéntame desde qué ciudad sales y a dónde quieres ir."
            )

        yield {"tipo": "token", "texto": respuesta}
        yield {
            "tipo": "fin",
            "respuesta": respuesta,
            "viajes_relacionados": viajes_relacionados,
        }

    @staticmethod
    async def _buscar_alternativas(
        args: dict, db: Connection, id_usuario: int | None
    ) -> dict | None:
        """Busca opciones reales en otras fechas o desde otras ciudades."""
        intentos: list[tuple[str, dict]] = []
        if args.get("fecha"):
            sin_fecha = {clave: valor for clave, valor in args.items() if clave != "fecha"}
            intentos.append(("fecha", sin_fecha))
        if args.get("origen"):
            intentos.append(("origen", {"destino": args["destino"]}))

        for tipo, consulta in intentos:
            if consulta == args:
                continue
            resultado = await asyncio.to_thread(
                execute, "search_routes", consulta, db, id_usuario
            )
            datos = resultado.get("datos")
            if (
                resultado.get("ok")
                and isinstance(datos, dict)
                and isinstance(datos.get("viajes"), list)
                and datos["viajes"]
            ):
                return {"tipo": tipo, "viajes": datos["viajes"][:3]}
        return None

    @staticmethod
    def _formatear(
        herramienta: str,
        resultado: dict,
        pide_precio: bool = False,
        solo_destino: bool = False,
        alternativas: dict | None = None,
    ) -> str:
        if not resultado.get("ok"):
            return resultado.get("error") or "No pude consultar esa información en este momento."
        datos = resultado.get("datos")

        if herramienta == "get_purchase_by_reference":
            compra = datos.get("compra") or {}
            tiquetes = datos.get("tiquetes") or []
            if not compra:
                return "No encontré una compra con esa referencia asociada a tu cuenta."
            lineas = [
                (
                    f"- {t.get('origen')} → {t.get('destino')} "
                    f"· salida {t.get('salida')} · "
                    f"{t.get('estado_tiquete')}"
                )
                for t in tiquetes
            ]
            detalle = "\n".join(lineas) if lineas else "La compra no tiene tiquetes asociados."
            return (
                f"Encontré tu compra {datos.get('referencia')}. Estado: {compra.get('estado')}. "
                f"Total: {_pesos(compra.get('total'))}.\nTus viajes:\n{detalle}"
            )

        if herramienta == "get_cancellation_policy":
            reglas = datos.get("reglas", [])
            lineas = [
                f"- {r['anticipacion']}: {r['porcentaje_reembolso']}% de reembolso"
                for r in reglas
            ]
            return (
                "Puedes cancelar desde la sección Mis viajes. Estos son los reembolsos "
                "según la anticipación (modo básico):\n"
                + "\n".join(lineas)
                + f"\n{datos.get('nota', '')}"
            )

        if herramienta == "get_payment_methods":
            metodos = ", ".join(datos.get("metodos", []))
            return (
                f"Métodos de pago disponibles (modo básico): {metodos}. El pago se "
                "realiza en la sección de compras; nunca te pediré datos de tarjeta "
                f"por el chat. {datos.get('nota', '')}"
            )

        if herramienta == "search_routes":
            return RulesService._formatear_rutas(
                datos,
                pide_precio=pide_precio,
                solo_destino=solo_destino,
                alternativas=alternativas,
            )

        if herramienta == "get_upcoming_trips":
            if not datos:
                return "No tienes viajes próximos activos registrados."
            lineas = [
                f"- {v.get('origen')} → {v.get('destino')} "
                f"({v.get('salida')}) · {v.get('estado_viaje')}"
                for v in datos[:5]
            ]
            return "Estos son tus próximos viajes:\n" + "\n".join(lineas)

        if herramienta == "get_ticket_details":
            if not datos:
                return "No encontré tiquetes asociados a tu cuenta."
            lineas = [
                f"- Tiquete {t.get('codigo')}: "
                f"{t.get('origen')} → {t.get('destino')} · {t.get('estado')}"
                for t in datos[:5]
            ]
            return "Estos son tus tiquetes recientes:\n" + "\n".join(lineas)

        return "Consulta completada."

    @staticmethod
    def _formatear_rutas(
        datos: dict,
        pide_precio: bool,
        solo_destino: bool,
        alternativas: dict | None = None,
    ) -> str:
        viajes = datos.get("viajes", [])
        origen = datos.get("origen")
        destino = datos.get("destino") or "tu destino"
        fecha = datos.get("fecha")

        if not viajes:
            if solo_destino:
                mensaje = f"No encontré salidas disponibles hacia {destino} en este momento."
                if fecha:
                    mensaje += f" No hay viajes programados para el {_fecha_legible(fecha)}."
            elif fecha:
                mensaje = (
                    f"No encontré salidas de {origen} a {destino} para el "
                    f"{_fecha_legible(fecha)}."
                )
            else:
                mensaje = (
                    f"Ahora mismo no hay salidas disponibles de {origen} a {destino}."
                )

            if alternativas:
                opciones = alternativas.get("viajes", [])[:3]
                if alternativas.get("tipo") == "fecha":
                    mensaje += " Sí encontré opciones en otras fechas:"
                else:
                    mensaje += " Desde otras ciudades sí hay opciones:"
                mensaje += "\n" + "\n".join(
                    f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
                    f"{v.get('origen')} → {v.get('destino')} · {_pesos(v.get('precio'))}"
                    for v in opciones
                )
            elif not origen:
                mensaje += " Dime desde qué ciudad viajas para buscar más opciones."
            else:
                mensaje += " ¿Quieres que revise otra fecha?"

            return mensaje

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
                f"El precio de {origen} a {destino} es desde {_pesos(minimo)}.\n"
                "Próximas salidas:\n" + "\n".join(lineas)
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
            f"Precios hacia {destino}:\n"
            + "\n".join(lineas)
            + "\nDime desde qué ciudad viajas para darte el precio exacto de tu ruta."
        )

    @staticmethod
    def _formatear_salidas(viajes: list[dict], origen: str | None, destino: str) -> str:
        if origen:
            lineas = [
                f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
                f"{_pesos(v.get('precio'))} · {v.get('sillas_disponibles', '?')} sillas libres"
                for v in viajes[:5]
            ]
            return (
                f"Salidas de {origen} a {destino}:\n" + "\n".join(lineas)
            )
        lineas = [
            f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
            f"{v.get('origen')} → {destino} · {_pesos(v.get('precio'))} · "
            f"{v.get('sillas_disponibles', '?')} sillas libres"
            for v in viajes[:5]
        ]
        return (
            f"Salidas hacia {destino}:\n"
            + "\n".join(lineas)
            + "\nDime desde qué ciudad viajas para filtrar tu ruta."
        )
