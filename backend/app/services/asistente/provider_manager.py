"""Selección de proveedores y fallback sin emitir respuestas parciales duplicadas.

Autor: Suley.
Modificado por: Suley.
Tarea: Evitar que el asistente quede sin respuesta y encadenar reglas.
"""

import asyncio
import hashlib
import logging
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy.engine import Connection

from app.core.config import Settings
from app.services.asistente.gemini_service import GeminiError, GeminiService
from app.services.asistente.groq_service import GroqService
from app.services.asistente.rules_service import RulesService
from app.services.asistente.sesiones import SesionBajoDemanda

logger = logging.getLogger(__name__)
_PROVEEDORES_CON_CREDENCIALES_INVALIDAS: set[tuple[str, str, str]] = set()

# Estados en los que tiene sentido probar otro modelo o caer a reglas.
ESTADOS_CON_FALLBACK = frozenset({400, 401, 403, 404, 408, 429, 500, 502, 503, 504})
# Errores de configuración: no se reintenta el siguiente modelo, pero sí se
# intenta responder con reglas para no dejar al usuario sin respuesta.
ESTADOS_SIN_SIGUIENTE_PROVEEDOR = frozenset({400, 401, 403})

PLAZO_TOTAL_POR_DEFECTO = 25.0
TIMEOUT_INTENTO_POR_DEFECTO = 9.0
RESERVA_REGLAS_MAXIMA = 5.0


def _texto_ultimo_usuario(historial: list[Any]) -> str | None:
    """Extrae el último mensaje de usuario sin incluir respuestas de herramientas."""
    for item in reversed(historial):
        rol = item.get("role") if isinstance(item, dict) else getattr(item, "role", None)
        if rol != "user":
            continue
        partes = (
            item.get("parts", [])
            if isinstance(item, dict)
            else getattr(item, "parts", []) or []
        )
        textos: list[str] = []
        for parte in partes:
            if isinstance(parte, dict):
                if parte.get("function_response") is not None:
                    continue
                textos.append(str(parte.get("text") or ""))
            else:
                if getattr(parte, "function_response", None) is not None:
                    continue
                textos.append(str(getattr(parte, "text", "") or ""))
        texto = "".join(textos).strip()
        if texto:
            return texto
    return None


async def _cerrar_generador(generador) -> None:
    """Cierra un generador asíncrono aunque la consulta se haya cancelado."""
    cerrar = getattr(generador, "aclose", None)
    if cerrar is None:
        return
    tarea = asyncio.create_task(cerrar())
    try:
        await asyncio.wait_for(asyncio.shield(tarea), timeout=0.2)
    except asyncio.TimeoutError:
        tarea.cancel()
    except asyncio.CancelledError:
        tarea.cancel()
        raise
    except Exception:  # noqa: BLE001 - cierre best-effort
        pass


def _respuesta_completa(eventos: list[dict]) -> bool:
    """Considera válida solo una respuesta final con texto no vacío."""
    return any(
        evento.get("tipo") == "fin" and str(evento.get("respuesta") or "").strip()
        for evento in eventos
    )


class ProviderManager:
    """Ejecuta proveedores en orden y solo publica los eventos del intento exitoso."""

    def __init__(self, settings: Settings, gemini_service_factory=None) -> None:
        self.settings = settings
        self.gemini_service_factory = gemini_service_factory or (
            lambda config, model: GeminiService(config, model=model)
        )

    GEMINI_MODEL = "gemini-3.5-flash-lite"
    GROQ_MODEL = "openai/gpt-oss-20b"

    def _proveedores(self) -> list[tuple[str, str, object]]:
        proveedores: list[tuple[str, str, object]] = []
        if self.settings.gemini_api_key:
            modelo_gemini = getattr(self.settings, "gemini_model", None) or self.GEMINI_MODEL
            if not self._credencial_invalida("gemini", modelo_gemini):
                proveedores.append((
                    "gemini",
                    modelo_gemini,
                    lambda: self.gemini_service_factory(self.settings, modelo_gemini),
                ))
        if self.settings.groq_api_key:
            if not self._credencial_invalida("groq", self.GROQ_MODEL):
                proveedores.append((
                    "groq",
                    self.GROQ_MODEL,
                    lambda: GroqService(self.settings),
                ))
        return proveedores

    def _clave_credencial(self, proveedor: str, modelo: str) -> tuple[str, str, str]:
        nombre = "gemini_api_key" if proveedor == "gemini" else "groq_api_key"
        clave = str(getattr(self.settings, nombre, "") or "")
        huella = hashlib.sha256(clave.encode("utf-8")).hexdigest()
        return proveedor, modelo, huella

    def _credencial_invalida(self, proveedor: str, modelo: str) -> bool:
        return self._clave_credencial(proveedor, modelo) in (
            _PROVEEDORES_CON_CREDENCIALES_INVALIDAS
        )

    def _plazo_total(self) -> float:
        valor = getattr(self.settings, "asistente_plazo_total_segundos", None)
        return float(valor) if valor and valor > 0 else PLAZO_TOTAL_POR_DEFECTO

    def _timeout_intento(self) -> float:
        valor = getattr(self.settings, "asistente_timeout_segundos", None)
        return float(valor) if valor and valor > 0 else TIMEOUT_INTENTO_POR_DEFECTO

    async def _recolectar_proveedor(
        self,
        crear_servicio,
        historial: list[dict],
        db: Connection | SesionBajoDemanda,
        id_usuario: int | None,
        segundos: float,
    ) -> list[dict]:
        """Recolecta un intento completo dentro de su propio límite de tiempo."""
        eventos: list[dict] = []
        generador = None
        try:
            async with asyncio.timeout(segundos):
                generador = crear_servicio().stream(historial, db, id_usuario)
                async for evento in generador:
                    eventos.append(evento)
        finally:
            if generador is not None:
                await _cerrar_generador(generador)
        return eventos

    async def _recolectar_reglas(
        self,
        mensaje: str,
        db: Connection | SesionBajoDemanda,
        id_usuario: int | None,
        segundos: float,
        historial: list[dict] | None = None,
    ) -> list[dict]:
        """Recolecta la respuesta de reglas dentro del plazo reservado."""
        eventos: list[dict] = []
        generador = RulesService().stream(mensaje, db, id_usuario, historial)
        try:
            async with asyncio.timeout(segundos):
                async for evento in generador:
                    eventos.append(evento)
        finally:
            await _cerrar_generador(generador)
        return eventos

    async def stream(
        self,
        historial: list[dict],
        db: Connection | SesionBajoDemanda,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Intenta los proveedores configurados y cae a reglas si ninguno responde.

        Publica los eventos de intento, almacena temporalmente la respuesta y descarta
        los fragmentos de proveedores fallidos. El plazo total garantiza que el
        consumidor siempre reciba una respuesta final o un error controlado.
        """
        mensaje = _texto_ultimo_usuario(historial)
        ultimo_error = GeminiError(503, "No hay proveedores de IA configurados.")
        loop = asyncio.get_running_loop()
        plazo = self._plazo_total()
        limite = loop.time() + plazo
        # Reserva parte del plazo para que las reglas puedan responder incluso
        # con configuraciones de prueba muy cortas.
        reserva = min(
            RESERVA_REGLAS_MAXIMA,
            max(0.2, plazo * 0.2),
            max(0.05, plazo * 0.5),
        )

        for proveedor, modelo, crear_servicio in self._proveedores():
            restante = limite - loop.time() - reserva
            if restante <= 0.05:
                logger.warning(
                    "Se agotó el plazo antes de intentar el proveedor %s:%s",
                    proveedor,
                    modelo,
                )
                break
            yield {"tipo": "intento", "proveedor": proveedor, "modelo": modelo}
            inicio = loop.time()
            try:
                eventos = await self._recolectar_proveedor(
                    crear_servicio,
                    historial,
                    db,
                    id_usuario,
                    max(0.05, min(self._timeout_intento(), restante)),
                )
                if not _respuesta_completa(eventos):
                    raise GeminiError(502, "El proveedor no completó la respuesta.")
                logger.info(
                    "Proveedor %s:%s respondió en %.2fs",
                    proveedor,
                    modelo,
                    loop.time() - inicio,
                )
                yield {"tipo": "proveedor", "proveedor": proveedor, "modelo": modelo}
                for evento in eventos:
                    yield evento
                return
            except TimeoutError as exc:
                ultimo_error = GeminiError(504, "El proveedor de IA tardó demasiado.")
                logger.warning(
                    "Proveedor %s:%s agotó el tiempo tras %.2fs",
                    proveedor,
                    modelo,
                    loop.time() - inicio,
                )
                _ = exc
            except GeminiError as exc:
                ultimo_error = exc
                if exc.status_code in {401, 403}:
                    _PROVEEDORES_CON_CREDENCIALES_INVALIDAS.add(
                        self._clave_credencial(proveedor, modelo)
                    )
                    logger.error(
                        "Credenciales no válidas para %s:%s; se omitirá en futuras consultas",
                        proveedor,
                        modelo,
                    )
                logger.warning(
                    "Proveedor %s:%s falló tras %.2fs (%s:%s)",
                    proveedor,
                    modelo,
                    loop.time() - inicio,
                    type(exc).__name__,
                    exc.status_code,
                )
                if exc.status_code not in ESTADOS_CON_FALLBACK:
                    break
                if exc.status_code in ESTADOS_SIN_SIGUIENTE_PROVEEDOR:
                    break
            except Exception as exc:  # noqa: BLE001 - se traduce a error seguro
                ultimo_error = GeminiError(
                    502, "No se pudo contactar con uno de los proveedores de IA."
                )
                logger.warning(
                    "Proveedor %s:%s falló tras %.2fs (%s)",
                    proveedor,
                    modelo,
                    loop.time() - inicio,
                    type(exc).__name__,
                )

        if mensaje:
            restante_reglas = limite - loop.time()
            if restante_reglas <= 0.05:
                raise ultimo_error
            try:
                eventos = await self._recolectar_reglas(
                    mensaje, db, id_usuario, restante_reglas, historial
                )
                if _respuesta_completa(eventos):
                    logger.info("El asistente respondió con reglas tras fallar los modelos")
                    yield {"tipo": "proveedor", "proveedor": "reglas", "modelo": None}
                    for evento in eventos:
                        yield evento
                    return
                logger.warning("Las reglas no produjeron una respuesta final")
            except TimeoutError:
                logger.warning("Las reglas agotaron el plazo de respuesta")
            except Exception as exc:  # noqa: BLE001 - nunca dejamos el stream abierto
                logger.warning("Las reglas fallaron (%s)", type(exc).__name__)

        raise ultimo_error
