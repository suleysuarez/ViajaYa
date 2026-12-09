"""Proveedor Groq mediante la API compatible con OpenAI.

Autor: Suley.
Modificado por: Suley.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from openai import APIConnectionError, APIStatusError, APITimeoutError, AsyncOpenAI, RateLimitError
from sqlalchemy.engine import Connection

from app.core.config import Settings
from app.services.asistente.gemini_service import GeminiError, estimar_tokens
from app.services.asistente.prompts import SYSTEM_PROMPT
from app.services.asistente.tool_runner import execute
from app.services.asistente.tools import FUNCTION_DECLARATIONS, PUBLIC_TOOL_NAMES, TOOL_NAMES

MAX_RONDAS_HERRAMIENTAS = 3
MAX_RESULTADO_HERRAMIENTA = 1800


def _normalizar_schema(valor: Any) -> Any:
    """Convierte los esquemas de Google a JSON Schema aceptado por OpenAI."""
    if isinstance(valor, list):
        return [_normalizar_schema(item) for item in valor]
    if not isinstance(valor, dict):
        return valor
    resultado = {}
    for clave, item in valor.items():
        if item is None:
            continue
        if clave == "type" and isinstance(item, str):
            resultado[clave] = item.lower()
        else:
            resultado[clave] = _normalizar_schema(item)
    return resultado


def _herramientas_disponibles(id_usuario: int | None) -> list[dict]:
    herramientas = []
    for declaracion in FUNCTION_DECLARATIONS:
        if declaracion.name not in TOOL_NAMES or (
            id_usuario is None and declaracion.name not in PUBLIC_TOOL_NAMES
        ):
            continue
        parametros = declaracion.parameters.model_dump(mode="json", exclude_none=True)
        herramientas.append({
            "type": "function",
            "function": {
                "name": declaracion.name,
                "description": declaracion.description or "",
                "parameters": _normalizar_schema(parametros),
            },
        })
    return herramientas


def _texto_mensaje(mensaje: dict) -> str:
    partes = mensaje.get("parts", [])
    return "".join(str(parte.get("text", "")) for parte in partes if isinstance(parte, dict))


class GroqService:
    """Chat completions con herramientas públicas; nunca recibe herramientas privadas."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        if client is not None:
            self.client = client
        elif settings.groq_api_key:
            self.client = AsyncOpenAI(
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=settings.groq_timeout_seconds,
                max_retries=0,
            )
        else:
            raise GeminiError(503, "El proveedor de respaldo no está configurado.")

    async def stream(
        self,
        historial: list[dict],
        db: Connection,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Consulta Groq con limites de salida y rondas de herramientas publicas.
        Emite eventos de uso, herramientas y respuesta, y traduce errores.
        """
        limite_salida = (
            self.settings.asistente_max_tokens_salida_registrado
            if id_usuario is not None
            else self.settings.asistente_max_tokens_salida_publico
        )
        mensajes = [{"role": "system", "content": SYSTEM_PROMPT}]
        for item in historial:
            rol = "assistant" if item.get("role") == "model" else item.get("role", "user")
            contenido = _texto_mensaje(item)
            if contenido:
                mensajes.append({"role": rol, "content": contenido})

        total_entrada = total_salida = 0
        viajes_relacionados: list[dict] = []
        try:
            for _ in range(MAX_RONDAS_HERRAMIENTAS):
                respuesta = await asyncio.wait_for(
                    self.client.chat.completions.create(
                        model="openai/gpt-oss-20b",
                        messages=mensajes,
                        tools=_herramientas_disponibles(id_usuario),
                        tool_choice="auto",
                        temperature=0.2,
                        max_tokens=limite_salida,
                    ),
                    timeout=self.settings.groq_timeout_seconds,
                )
                uso = respuesta.usage
                entrada = int(getattr(uso, "prompt_tokens", 0) or 0)
                salida = int(getattr(uso, "completion_tokens", 0) or 0)
                total_entrada += entrada
                total_salida += salida

                eleccion = respuesta.choices[0]
                mensaje = eleccion.message
                texto = mensaje.content or ""
                llamadas = mensaje.tool_calls or []
                yield {
                    "tipo": "uso",
                    "tokens_entrada": entrada or estimar_tokens(
                        json.dumps(mensajes, ensure_ascii=False)
                    ),
                    "tokens_salida": salida or estimar_tokens(texto),
                }

                if not llamadas:
                    if texto:
                        yield {"tipo": "token", "texto": texto}
                    yield {
                        "tipo": "fin",
                        "respuesta": texto,
                        "tokens_entrada": total_entrada,
                        "tokens_salida": total_salida,
                        "viajes_relacionados": viajes_relacionados,
                    }
                    return

                mensajes.append({
                    "role": "assistant",
                    "content": texto or None,
                    "tool_calls": [
                        {
                            "id": llamada.id,
                            "type": "function",
                            "function": {
                                "name": llamada.function.name,
                                "arguments": llamada.function.arguments,
                            },
                        }
                        for llamada in llamadas
                    ],
                })
                for llamada in llamadas:
                    nombre = llamada.function.name
                    if nombre not in TOOL_NAMES or (
                        id_usuario is None and nombre not in PUBLIC_TOOL_NAMES
                    ):
                        resultado = {"ok": False, "error": "Herramienta no disponible."}
                    else:
                        try:
                            argumentos = json.loads(llamada.function.arguments or "{}")
                            if not isinstance(argumentos, dict):
                                raise ValueError("Argumentos de herramienta inválidos.")
                            # La consulta a PostgreSQL es síncrona: se ejecuta
                            # fuera del bucle de eventos.
                            resultado = await asyncio.to_thread(
                                execute, nombre, argumentos, db, id_usuario
                            )
                        except (TypeError, ValueError):
                            resultado = {
                                "ok": False,
                                "error": "Argumentos de herramienta inválidos.",
                            }
                    datos = resultado.get("datos")
                    if (
                        nombre == "search_routes"
                        and resultado.get("ok")
                        and isinstance(datos, dict)
                        and isinstance(datos.get("viajes"), list)
                    ):
                        viajes_relacionados = datos["viajes"][:5]
                    serializado = json.dumps(resultado, ensure_ascii=False, default=str)
                    if len(serializado) > MAX_RESULTADO_HERRAMIENTA:
                        resultado = {
                            "ok": False,
                            "error": "Resultado demasiado extenso; consulta la plataforma.",
                        }
                    yield {
                        "tipo": "herramienta",
                        "nombre": nombre,
                        "estado": "ok" if resultado.get("ok") else "error",
                    }
                    mensajes.append({
                        "role": "tool",
                        "tool_call_id": llamada.id,
                        "content": json.dumps(resultado, ensure_ascii=False, default=str),
                    })

            raise GeminiError(502, "No se pudo completar la respuesta del asistente.")
        except asyncio.TimeoutError as exc:
            raise GeminiError(504, "El proveedor de IA tardó demasiado.") from exc
        except RateLimitError as exc:
            raise GeminiError(503, "El proveedor de respaldo agotó su cuota.") from exc
        except APITimeoutError as exc:
            raise GeminiError(504, "El proveedor de IA tardó demasiado.") from exc
        except APIStatusError as exc:
            if exc.status_code in (400, 401, 403, 404):
                raise GeminiError(
                    exc.status_code, "La configuración del proveedor de IA no es válida."
                ) from exc
            raise GeminiError(502, "El proveedor de IA no está disponible.") from exc
        except APIConnectionError as exc:
            raise GeminiError(502, "No se pudo contactar con el proveedor de IA.") from exc
        except Exception as exc:
            raise GeminiError(
                502, "No se pudo completar la respuesta con el proveedor de respaldo."
            ) from exc
