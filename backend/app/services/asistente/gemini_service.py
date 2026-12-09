"""Comunicación con Gemini: Function Calling público y métricas de tokens.

Autor: Suley.
Modificado por: Suley.
Tarea: Historial de chats y control de tokens.
"""

import asyncio
import json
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
from app.services.asistente.tools import FUNCTION_DECLARATIONS, PUBLIC_TOOL_NAMES

MAX_RONDAS_HERRAMIENTAS = 3
MAX_RESULTADO_HERRAMIENTA = 1800


class GeminiError(Exception):
    """Error seguro para traducir a HTTP sin exponer credenciales ni detalles internos."""

    def __init__(self, status_code: int, mensaje: str) -> None:
        super().__init__(mensaje)
        self.status_code = status_code
        self.mensaje = mensaje


def estimar_tokens(texto: str) -> int:
    """Estimación conservadora sin llamadas adicionales al proveedor."""
    return max(1, (len(texto) + 3) // 4) if texto else 0


class GeminiService:
    """Orquesta Gemini sin exponer al proveedor datos personales de compras o tiquetes."""

    DEFAULT_MODEL = "gemini-3.5-flash-lite"

    def __init__(
        self,
        settings: Settings | None = None,
        client: Any | None = None,
        model: str | None = None,
    ) -> None:
        self.settings = settings or app_settings
        self.model = model or self.settings.gemini_model or self.DEFAULT_MODEL
        self._client = client or self._crear_cliente()

    def _crear_cliente(self) -> Any:
        if not self.settings.gemini_api_key:
            raise GeminiError(503, "El asistente de IA no está configurado.")
        return genai.Client(
            api_key=self.settings.gemini_api_key,
            # HttpOptions.timeout se expresa en milisegundos (el SDK lo divide
            # entre 1000 para httpx), mientras que la configuración está en segundos.
            http_options=types.HttpOptions(
                timeout=int(self.settings.gemini_timeout_seconds * 1000)
            ),
        )

    def _config(self, id_usuario: int | None = None) -> types.GenerateContentConfig:
        _ = id_usuario
        declaraciones_publicas = [
            declaracion
            for declaracion in FUNCTION_DECLARATIONS
            if declaracion.name in PUBLIC_TOOL_NAMES
        ]
        limite_salida = (
            self.settings.asistente_max_tokens_salida_registrado
            if id_usuario is not None
            else self.settings.asistente_max_tokens_salida_publico
        )
        return types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=declaraciones_publicas)],
            tool_config=types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(
                    # En modo AUTO no se permite allowed_function_names
                    # (la API responde 400 si se envía).
                    mode=types.FunctionCallingConfigMode.AUTO,
                )
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            temperature=0.2,
            max_output_tokens=limite_salida,
        )

    def _limitar_contenidos(
        self, contents: list[Any], id_usuario: int | None
    ) -> tuple[list[Any], int]:
        """Conserva sistema y pregunta actual; recorta historial antes que resultados."""
        maximo = (
            self.settings.asistente_max_tokens_entrada_registrado
            if id_usuario is not None
            else self.settings.asistente_max_tokens_entrada_publico
        )
        esquema = [
            declaracion.model_dump(exclude_none=True)
            for declaracion in FUNCTION_DECLARATIONS
            if declaracion.name in PUBLIC_TOOL_NAMES
        ]
        presupuesto = max(
            1,
            maximo - estimar_tokens(SYSTEM_PROMPT) - estimar_tokens(json.dumps(esquema)),
        )
        contenido = list(contents)

        def partes(item: Any) -> list:
            """Extrae las partes de un mensaje representado como objeto o
            diccionario.
            """
            if isinstance(item, dict):
                return item.get("parts", [])
            return getattr(item, "parts", []) or []

        def es_protocolo(item: Any) -> bool:
            """Identifica mensajes con llamadas o respuestas de herramientas."""
            return any(
                (
                    (
                        parte.get("function_call") is not None
                        or parte.get("function_response") is not None
                    )
                    if isinstance(parte, dict)
                    else (
                        getattr(parte, "function_call", None) is not None
                        or getattr(parte, "function_response", None) is not None
                    )
                )
                for parte in partes(item)
            )

        def texto_item(item: Any) -> str:
            """Serializa el rol, texto y datos de herramientas de un mensaje."""
            rol = item.get("role", "") if isinstance(item, dict) else getattr(item, "role", "")
            fragmentos = [str(rol)]
            for parte in partes(item):
                if isinstance(parte, dict):
                    fragmentos.append(str(parte.get("text", "")))
                    llamada = parte.get("function_call") or parte.get("function_response")
                else:
                    fragmentos.append(str(getattr(parte, "text", "") or ""))
                    llamada = (
                        getattr(parte, "function_call", None)
                        or getattr(parte, "function_response", None)
                    )
                if llamada is not None:
                    fragmentos.append(json.dumps(llamada, ensure_ascii=False, default=str))
            return "".join(fragmentos)

        def tokens_actuales() -> int:
            """Estima los tokens del contenido acumulado."""
            return estimar_tokens("".join(texto_item(item) for item in contenido))

        # La última intervención del usuario se conserva siempre. Se descartan únicamente
        # intervenciones antiguas, nunca el mensaje actual ni el protocolo function-call.
        indice_actual = next(
            (
                i for i in range(len(contenido) - 1, -1, -1)
                if not es_protocolo(contenido[i])
                and (
                    (isinstance(contenido[i], dict) and contenido[i].get("role") == "user")
                    or getattr(contenido[i], "role", None) == "user"
                )
            ),
            len(contenido) - 1,
        )
        while tokens_actuales() > presupuesto and len(contenido) > 1:
            indice = next(
                (
                    i for i, item in enumerate(contenido)
                    if i != indice_actual and not es_protocolo(item)
                ),
                None,
            )
            if indice is None:
                break
            contenido.pop(indice)
            if indice < indice_actual:
                indice_actual -= 1

        if tokens_actuales() > presupuesto:
            for item in contenido:
                for parte in partes(item):
                    llamada = (
                        parte.get("function_response")
                        if isinstance(parte, dict)
                        else getattr(parte, "function_response", None)
                    )
                    if llamada is None:
                        continue
                    respuesta = (
                        llamada.get("response")
                        if isinstance(llamada, dict)
                        else llamada.response
                    )
                    serializado = json.dumps(respuesta, ensure_ascii=False, default=str)
                    max_chars = max(256, presupuesto * 4 // max(1, len(partes(item))))
                    if len(serializado) > max_chars:
                        reducido = {
                            "ok": False,
                            "error": "Resultado resumido por límite de contexto.",
                            "resumen": serializado[: max_chars - 3] + "...",
                        }
                        if isinstance(llamada, dict):
                            llamada["response"] = reducido
                        else:
                            llamada.response = reducido

        estimacion = estimar_tokens(
            SYSTEM_PROMPT + "".join(texto_item(item) for item in contenido)
            + json.dumps(esquema, ensure_ascii=False, default=str)
        )
        return contenido, min(maximo, estimacion)

    async def stream(
        self,
        historial: list[dict],
        db: Connection,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Emite texto, herramientas y tokens agregados de cada llamada al modelo."""
        contents: list[Any] = [dict(mensaje) for mensaje in historial]
        tokens_entrada_total = 0
        tokens_salida_total = 0
        estimacion_entrada_total = 0
        estimacion_salida_total = 0
        viajes_relacionados: list[dict] = []
        try:
            for _ in range(MAX_RONDAS_HERRAMIENTAS):
                contenidos, estimacion_entrada = self._limitar_contenidos(contents, id_usuario)
                texto: list[str] = []
                llamadas: list[types.FunctionCall] = []
                partes_llamada: list[types.Part] = []
                uso_sdk = None
                stream = await self._client.aio.models.generate_content_stream(
                    model=self.model,
                    contents=contenidos,
                    config=self._config(id_usuario),
                )
                # El SDK devuelve un iterador asíncrono que debe cerrarse también
                # cuando el plazo total cancela la consulta a mitad de la respuesta.
                try:
                    async for chunk in stream:
                        metadatos = getattr(chunk, "usage_metadata", None)
                        if metadatos is not None:
                            uso_sdk = metadatos
                        for candidato in chunk.candidates or []:
                            for parte in candidato.content.parts or []:
                                if parte.text:
                                    texto.append(parte.text)
                                    yield {"tipo": "token", "texto": parte.text}
                                if parte.function_call:
                                    llamadas.append(parte.function_call)
                                    # Se conserva la parte original (con su
                                    # thought_signature) para poder reenviarla.
                                    partes_llamada.append(parte)
                finally:
                    cerrar = getattr(stream, "aclose", None)
                    if cerrar is not None:
                        tarea_cierre = asyncio.create_task(cerrar())
                        try:
                            await asyncio.wait_for(
                                asyncio.shield(tarea_cierre), timeout=0.2
                            )
                        except asyncio.TimeoutError:
                            tarea_cierre.cancel()
                        except asyncio.CancelledError:
                            tarea_cierre.cancel()
                            raise
                        except Exception:  # noqa: BLE001 - cierre best-effort
                            pass

                salida_texto = "".join(texto)
                salida_estimable = salida_texto + json.dumps(
                    [
                        {"name": llamada.name, "args": dict(llamada.args or {})}
                        for llamada in llamadas
                    ],
                    ensure_ascii=False,
                    default=str,
                )
                if uso_sdk is not None:
                    entrada = int(
                        getattr(uso_sdk, "prompt_token_count", 0)
                        or getattr(uso_sdk, "input_token_count", 0)
                        or 0
                    )
                    salida = int(
                        getattr(uso_sdk, "candidates_token_count", 0)
                        or getattr(uso_sdk, "output_token_count", 0)
                        or 0
                    )
                    tokens_entrada_total += entrada or estimacion_entrada
                    tokens_salida_total += salida or estimar_tokens(salida_estimable)
                else:
                    estimacion_entrada_total += estimacion_entrada
                    estimacion_salida_total += estimar_tokens(salida_estimable)

                if uso_sdk is not None:
                    entrada_ronda = entrada or estimacion_entrada
                    salida_ronda = salida or estimar_tokens(salida_estimable)
                else:
                    entrada_ronda = estimacion_entrada
                    salida_ronda = estimar_tokens(salida_estimable)
                yield {
                    "tipo": "uso",
                    "tokens_entrada": entrada_ronda,
                    "tokens_salida": salida_ronda,
                }

                if not llamadas:
                    yield {
                        "tipo": "fin",
                        "respuesta": salida_texto,
                        "tokens_entrada": tokens_entrada_total + estimacion_entrada_total,
                        "tokens_salida": tokens_salida_total + estimacion_salida_total,
                        "viajes_relacionados": viajes_relacionados,
                    }
                    return

                contents.append(
                    types.Content(
                        role="model",
                        parts=partes_llamada,
                    )
                )
                respuestas: list[types.Part] = []
                for llamada in llamadas:
                    nombre = llamada.name or ""
                    if id_usuario is None and nombre not in PUBLIC_TOOL_NAMES:
                        resultado = {"ok": False, "error": "Herramienta no disponible."}
                    else:
                        try:
                            if not isinstance(llamada.args, dict):
                                raise ValueError("Argumentos de herramienta inválidos.")
                            argumentos = dict(llamada.args)
                        except (TypeError, ValueError):
                            resultado = {
                                "ok": False,
                                "error": "Argumentos de herramienta inválidos.",
                            }
                            argumentos = None
                        try:
                            if argumentos is not None:
                                # La consulta a PostgreSQL se ejecuta fuera del
                                # bucle de eventos.
                                resultado = await asyncio.to_thread(
                                    execute, nombre, argumentos, db, id_usuario
                                )
                        except Exception:  # noqa: BLE001 - se devuelve error seguro
                            resultado = {
                                "ok": False,
                                "error": "No se pudo ejecutar la herramienta.",
                            }
                    datos = resultado.get("datos")
                    if (
                        nombre == "search_routes"
                        and resultado.get("ok")
                        and isinstance(datos, dict)
                        and isinstance(datos.get("viajes"), list)
                    ):
                        viajes_relacionados = datos["viajes"][:5]
                    # Nunca se adjuntan al prompt datos de compras, documentos o tiquetes.
                    serializado = json.dumps(resultado, ensure_ascii=False, default=str)
                    if len(serializado) > MAX_RESULTADO_HERRAMIENTA:
                        resultado = {
                            "ok": False,
                            "error": "Resultado demasiado extenso; consulta la plataforma.",
                        }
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
                raise GeminiError(
                    503, "El proveedor de IA agotó su cuota. Intenta más tarde."
                ) from exc
            if exc.code in (400, 401, 403, 404):
                raise GeminiError(
                    int(exc.code), "La configuración del proveedor de IA no es válida."
                ) from exc
            raise GeminiError(502, "El proveedor de IA no está disponible.") from exc
        except GeminiError:
            raise
        except Exception as exc:
            raise GeminiError(502, "No se pudo contactar con el proveedor de IA.") from exc
