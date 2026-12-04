"""Proveedor de respuestas basado en reglas para el modo básico del asistente."""

import re
import unicodedata
from collections.abc import AsyncIterator

from sqlalchemy.engine import Connection

from app.services.asistente.tool_runner import execute

_PATRON_FECHA = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_PATRON_RUTA = re.compile(
    r"(?:de|desde)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)\s+"
    r"(?:a|hasta|hacia)\s+([A-Za-zÁÉÍÓÚÜÑáéíóúüñ\s]{2,40}?)(?:\s+el\s+\d{4}-\d{2}-\d{2}|[?.!,]|$)",
    re.IGNORECASE,
)


def _normalizar(texto: str) -> str:
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )
    return sin_tildes.lower().strip()


class RulesService:
    """Responde consultas frecuentes usando únicamente herramientas locales de solo lectura."""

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
            coincidencia = _PATRON_RUTA.search(mensaje)
            if coincidencia:
                origen = coincidencia.group(1).strip()
                destino = coincidencia.group(2).strip()
                args = {"origen": origen, "destino": destino}
                fecha = _PATRON_FECHA.search(mensaje)
                if fecha:
                    args["fecha"] = fecha.group(1)
                herramienta = "search_routes"

        if herramienta is not None:
            resultado = execute(herramienta, args, db, id_usuario)
            yield {
                "tipo": "herramienta",
                "nombre": herramienta,
                "estado": "ok" if resultado["ok"] else "error",
            }
            respuesta = self._formatear(herramienta, resultado)
        else:
            respuesta = (
                "Estoy en modo básico. Puedo ayudarte con rutas (por ejemplo: "
                "'salidas de Pamplona a Cúcuta'), la política de cancelación y los métodos de pago"
                + (
                    ", además de tus próximos viajes y tiquetes."
                    if id_usuario is not None
                    else ". Inicia sesión para consultar tus viajes o tiquetes."
                )
            )

        yield {"tipo": "token", "texto": respuesta}
        yield {"tipo": "fin", "respuesta": respuesta}

    @staticmethod
    def _formatear(herramienta: str, resultado: dict) -> str:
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
            viajes = datos.get("viajes", [])
            if not viajes:
                return (
                    f"No encontré salidas disponibles de {datos.get('origen')} a "
                    f"{datos.get('destino')} en este momento. Revisa la cartelera para más fechas."
                )
            lineas = [
                f"- {v.get('fecha_salida')} {str(v.get('hora_salida', ''))[:5]} · "
                f"${v.get('precio')} · {v.get('sillas_disponibles', '?')} sillas libres"
                for v in viajes[:5]
            ]
            return (
                f"Salidas de {datos.get('origen')} a {datos.get('destino')} (modo básico):\n"
                + "\n".join(lineas)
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
