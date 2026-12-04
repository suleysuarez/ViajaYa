"""Comunicación con Gemini: streaming, function calling y errores controlados."""

import asyncio
from collections.abc import AsyncIterator
from typing import Any

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from sqlalchemy.engine import Connection

from app.core.config import Settings
from app.core.config import settings as app_settings
from app.services.asistente.prompts import SYSTEM_PROMPT
from app.services.asistente.tool_runner import execute
from app.services.asistente.tools import PUBLIC_TOOL_NAMES, TOOL_NAMES, TOOLS

MAX_RONDAS_HERRAMIENTAS = 3


class GeminiError(Exception):
    """Error seguro para traducir a HTTP sin exponer credenciales ni detalles internos."""

    def __init__(self, status_code: int, mensaje: str) -> None:
        super().__init__(mensaje)
        self.status_code = status_code
        self.mensaje = mensaje


class GeminiService:
    """Orquesta el modelo con herramientas locales de solo lectura."""

    def __init__(
        self,
        settings: Settings | None = None,
        client: Any | None = None,
    ) -> None:
        self.settings = settings or app_settings
        self._client = client or self._crear_cliente()

    def _crear_cliente(self) -> Any:
        if not self.settings.gemini_api_key:
            raise GeminiError(503, "El asistente de IA no está configurado.")
        return genai.Client(
            api_key=self.settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=self.settings.gemini_timeout_seconds),
        )

    def _config(self, id_usuario: int | None = None) -> types.GenerateContentConfig:
        permitidas = sorted(TOOL_NAMES if id_usuario is not None else PUBLIC_TOOL_NAMES)
        return types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=TOOLS,
            tool_config=types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(
                    mode=types.FunctionCallingConfigMode.AUTO,
                    allowed_function_names=permitidas,
                )
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
            max_output_tokens=800,
        )

    async def stream(
        self,
        historial: list[dict],
        db: Connection,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Emite deltas de texto y eventos de herramientas al router SSE."""
        contents: list[Any] = [dict(mensaje) for mensaje in historial]
        try:
            for _ in range(MAX_RONDAS_HERRAMIENTAS):
                texto: list[str] = []
                llamadas: list[types.FunctionCall] = []
                async for chunk in self._client.aio.models.generate_content_stream(
                    model=self.settings.gemini_model,
                    contents=contents,
                    config=self._config(id_usuario),
                ):
                    for candidato in chunk.candidates or []:
                        for parte in candidato.content.parts or []:
                            if parte.text:
                                texto.append(parte.text)
                                yield {"tipo": "token", "texto": parte.text}
                            if parte.function_call:
                                llamadas.append(parte.function_call)
                if not llamadas:
                    yield {"tipo": "fin", "respuesta": "".join(texto)}
                    return

                contents.append(
                    types.Content(
                        role="model",
                        parts=[types.Part(function_call=llamada) for llamada in llamadas],
                    )
                )
                respuestas: list[types.Part] = []
                for llamada in llamadas:
                    nombre = llamada.name or ""
                    resultado = execute(nombre, dict(llamada.args or {}), db, id_usuario)
                    yield {
                        "tipo": "herramienta",
                        "nombre": nombre,
                        "estado": "ok" if resultado["ok"] else "error",
                    }
                    respuestas.append(
                        types.Part(
                            function_response=types.FunctionResponse(
                                name=nombre,
                                response=resultado,
                                id=llamada.id,
                            )
                        )
                    )
                contents.append(types.Content(role="user", parts=respuestas))
            raise GeminiError(502, "No se pudo completar la respuesta del asistente.")
        except asyncio.TimeoutError as exc:
            raise GeminiError(504, "El proveedor de IA tardó demasiado.") from exc
        except genai_errors.APIError as exc:
            if exc.code == 429:
                mensaje = "El proveedor de IA agotó su cuota. Intenta más tarde."
                raise GeminiError(503, mensaje) from exc
            raise GeminiError(502, "El proveedor de IA no está disponible.") from exc
        except GeminiError:
            raise
        except Exception as exc:
            raise GeminiError(502, "No se pudo contactar con el proveedor de IA.") from exc
