"""Selección de proveedores y fallback sin emitir respuestas parciales duplicadas."""

from collections.abc import AsyncIterator

from sqlalchemy.engine import Connection

from app.core.config import Settings
from app.services.asistente.gemini_service import GeminiError, GeminiService
from app.services.asistente.groq_service import GroqService


class ProviderManager:
    """Ejecuta proveedores en orden y solo publica los eventos del intento exitoso."""

    def __init__(self, settings: Settings, gemini_service_factory=None) -> None:
        self.settings = settings
        self.gemini_service_factory = gemini_service_factory or (
            lambda config, model: GeminiService(config, model=model)
        )

    def _proveedores(self) -> list[tuple[str, str, object]]:
        proveedores: list[tuple[str, str, object]] = []
        if self.settings.gemini_api_key:
            proveedores.append((
                "gemini",
                self.settings.gemini_model,
                lambda: self.gemini_service_factory(self.settings, self.settings.gemini_model),
            ))
            if self.settings.gemini_fallback_model != self.settings.gemini_model:
                proveedores.append((
                    "gemini",
                    self.settings.gemini_fallback_model,
                    lambda: self.gemini_service_factory(
                        self.settings, self.settings.gemini_fallback_model
                    ),
                ))
        if self.settings.groq_api_key:
            proveedores.append((
                "groq",
                self.settings.groq_model,
                lambda: GroqService(self.settings),
            ))
        return proveedores

    async def stream(
        self,
        historial: list[dict],
        db: Connection,
        id_usuario: int | None,
    ) -> AsyncIterator[dict]:
        """Intenta los proveedores configurados hasta completar una respuesta.

        Publica los eventos de intento, almacena temporalmente la respuesta y descarta
        los fragmentos de proveedores fallidos. Los errores de configuracion no
        recuperables interrumpen el proceso.
        """
        ultimo_error = GeminiError(503, "No hay proveedores de IA configurados.")
        for proveedor, modelo, crear_servicio in self._proveedores():
            yield {"tipo": "intento", "proveedor": proveedor, "modelo": modelo}
            try:
                servicio = crear_servicio()
                eventos = []
                async for evento in servicio.stream(historial, db, id_usuario):
                    eventos.append(evento)
                if not any(evento.get("tipo") == "fin" for evento in eventos):
                    raise GeminiError(502, "El proveedor no completó la respuesta.")
                yield {"tipo": "proveedor", "proveedor": proveedor, "modelo": modelo}
                for evento in eventos:
                    yield evento
                return
            except GeminiError as exc:
                ultimo_error = exc
                if exc.status_code not in (408, 429, 500, 502, 503, 504):
                    raise
            except Exception:
                ultimo_error = GeminiError(
                    502, "No se pudo contactar con uno de los proveedores de IA."
                )
        raise ultimo_error
