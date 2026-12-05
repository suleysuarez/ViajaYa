"""Pruebas del fallback de proveedores del asistente."""

import asyncio
from types import SimpleNamespace

import pytest

from app.services.asistente import provider_manager
from app.services.asistente.gemini_service import GeminiError


def _settings(**overrides):
    valores = {
        "gemini_api_key": "gemini-key",
        "gemini_model": "gemini-primary",
        "gemini_fallback_model": "gemini-secondary",
        "groq_api_key": "groq-key",
        "groq_model": "groq-model",
    }
    valores.update(overrides)
    return SimpleNamespace(**valores)


def test_fallback_descarta_fragmentos_del_proveedor_fallido(monkeypatch):
    class ServicioFallido:
        async def stream(self, *_args):
            yield {"tipo": "token", "texto": "fragmento parcial"}
            raise GeminiError(503, "cuota")

    class ServicioExitoso:
        async def stream(self, *_args):
            yield {"tipo": "token", "texto": "respuesta correcta"}
            yield {"tipo": "fin", "respuesta": "respuesta correcta"}

    monkeypatch.setattr(
        provider_manager,
        "GeminiService",
        lambda _settings, model: (
            ServicioFallido() if model == "gemini-primary" else ServicioExitoso()
        ),
    )
    monkeypatch.setattr(
        provider_manager, "GroqService", lambda _settings: ServicioExitoso()
    )

    async def ejecutar():
        return [
            item async for item in provider_manager.ProviderManager(_settings()).stream(
                [{"role": "user", "parts": [{"text": "hola"}]}], None, None
            )
        ]

    eventos = asyncio.run(ejecutar())
    tokens = [item["texto"] for item in eventos if item["tipo"] == "token"]
    proveedores = [item for item in eventos if item["tipo"] == "proveedor"]

    assert tokens == ["respuesta correcta"]
    assert proveedores == [
        {"tipo": "proveedor", "proveedor": "gemini", "modelo": "gemini-secondary"}
    ]
    assert [item["modelo"] for item in eventos if item["tipo"] == "intento"] == [
        "gemini-primary",
        "gemini-secondary",
    ]


def test_error_de_configuracion_no_intenta_el_siguiente_proveedor(monkeypatch):
    class ServicioInvalido:
        async def stream(self, *_args):
            raise GeminiError(401, "credencial inválida")
            yield  # pragma: no cover

    monkeypatch.setattr(
        provider_manager, "GeminiService", lambda *_args, **_kwargs: ServicioInvalido()
    )
    groq = SimpleNamespace(llamado=False)

    def crear_groq(_settings):
        groq.llamado = True
        raise AssertionError("No debe intentar Groq tras un 401")

    monkeypatch.setattr(provider_manager, "GroqService", crear_groq)

    async def ejecutar():
        return [
            item async for item in provider_manager.ProviderManager(_settings()).stream(
                [{"role": "user", "parts": [{"text": "hola"}]}], None, None
            )
        ]

    with pytest.raises(GeminiError) as error:
        asyncio.run(ejecutar())
    assert error.value.status_code == 401
    assert groq.llamado is False


def test_sin_claves_no_intenta_proveedores():
    async def ejecutar():
        return [
            item async for item in provider_manager.ProviderManager(
                _settings(gemini_api_key=None, groq_api_key=None)
            ).stream([], None, None)
        ]

    with pytest.raises(GeminiError) as error:
        asyncio.run(ejecutar())
    assert error.value.status_code == 503
