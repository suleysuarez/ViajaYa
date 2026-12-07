"""Pruebas del fallback de proveedores del asistente."""

# Modificado por: Suley.

import asyncio
from types import SimpleNamespace

import pytest

from app.services.asistente import provider_manager
from app.services.asistente.gemini_service import GeminiError


def _settings(**overrides):
    valores = {
        "gemini_api_key": "gemini-key",
        "gemini_model": provider_manager.ProviderManager.GEMINI_MODEL,
        "groq_api_key": "groq-key",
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
        lambda _settings, model: ServicioFallido(),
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
        {
            "tipo": "proveedor",
            "proveedor": "groq",
            "modelo": provider_manager.ProviderManager.GROQ_MODEL,
        }
    ]
    assert [item["modelo"] for item in eventos if item["tipo"] == "intento"] == [
        provider_manager.ProviderManager.GEMINI_MODEL,
        provider_manager.ProviderManager.GROQ_MODEL,
    ]


def test_error_de_configuracion_cae_a_reglas_sin_intentar_el_siguiente(monkeypatch):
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

    eventos = asyncio.run(ejecutar())

    assert groq.llamado is False
    assert {"tipo": "proveedor", "proveedor": "reglas", "modelo": None} in eventos
    assert eventos[-1]["tipo"] == "fin"
    assert eventos[-1]["respuesta"]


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


def _recolectar(manager, historial=None):
    async def ejecutar():
        return [
            item
            async for item in manager.stream(
                historial or [{"role": "user", "parts": [{"text": "hola"}]}],
                None,
                None,
            )
        ]

    return asyncio.run(ejecutar())


def test_plazo_agotado_cae_a_reglas(monkeypatch):
    class ServicioColgado:
        async def stream(self, *_args):
            await asyncio.sleep(10)
            yield  # pragma: no cover

    class ReglasRapidas:
        async def stream(self, *_args):
            yield {"tipo": "token", "texto": "respuesta de reglas"}
            yield {"tipo": "fin", "respuesta": "respuesta de reglas"}

    monkeypatch.setattr(
        provider_manager, "GeminiService", lambda *_args, **_kwargs: ServicioColgado()
    )
    monkeypatch.setattr(provider_manager, "RulesService", ReglasRapidas)

    eventos = _recolectar(
        provider_manager.ProviderManager(
            _settings(
                groq_api_key=None,
                asistente_timeout_segundos=0.02,
                asistente_plazo_total_segundos=0.5,
            )
        )
    )

    assert [e["texto"] for e in eventos if e["tipo"] == "token"] == ["respuesta de reglas"]
    assert {"tipo": "proveedor", "proveedor": "reglas", "modelo": None} in eventos
    assert eventos[-1]["tipo"] == "fin"


def test_respuesta_vacia_cae_a_reglas(monkeypatch):
    class ServicioVacio:
        async def stream(self, *_args):
            yield {"tipo": "token", "texto": "   "}

    class ReglasRapidas:
        async def stream(self, *_args):
            yield {"tipo": "fin", "respuesta": "respuesta de reglas"}

    monkeypatch.setattr(
        provider_manager, "GeminiService", lambda *_args, **_kwargs: ServicioVacio()
    )
    monkeypatch.setattr(provider_manager, "RulesService", ReglasRapidas)

    eventos = _recolectar(
        provider_manager.ProviderManager(_settings(groq_api_key=None))
    )

    assert eventos[-1]["tipo"] == "fin"
    assert eventos[-1]["respuesta"] == "respuesta de reglas"
    assert {"tipo": "proveedor", "proveedor": "reglas", "modelo": None} in eventos


def test_429_pasa_al_siguiente_proveedor(monkeypatch):
    class Servicio429:
        async def stream(self, *_args):
            raise GeminiError(429, "cuota")
            yield  # pragma: no cover

    class ServicioExitoso:
        async def stream(self, *_args):
            yield {"tipo": "fin", "respuesta": "ok"}

    monkeypatch.setattr(
        provider_manager, "GeminiService", lambda *_args, **_kwargs: Servicio429()
    )
    monkeypatch.setattr(
        provider_manager, "GroqService", lambda _settings: ServicioExitoso()
    )

    eventos = _recolectar(provider_manager.ProviderManager(_settings()))

    assert eventos[-1]["tipo"] == "fin"
    assert eventos[-1]["respuesta"] == "ok"
    assert [e["proveedor"] for e in eventos if e["tipo"] == "proveedor"] == ["groq"]


def test_credencial_invalida_se_omite_en_siguientes_consultas(monkeypatch):
    class ServicioInvalido:
        llamadas = 0

        async def stream(self, *_args):
            self.llamadas += 1
            raise GeminiError(401, "credencial inválida")
            yield  # pragma: no cover

    servicio = ServicioInvalido()
    monkeypatch.setattr(
        provider_manager,
        "GeminiService",
        lambda *_args, **_kwargs: servicio,
    )
    opciones = _settings(
        gemini_api_key="invalid-key-unique-for-this-test",
        groq_api_key=None,
    )

    _recolectar(provider_manager.ProviderManager(opciones))
    _recolectar(provider_manager.ProviderManager(opciones))

    assert servicio.llamadas == 1


def test_sin_claves_responde_con_reglas():
    eventos = _recolectar(
        provider_manager.ProviderManager(
            _settings(gemini_api_key=None, groq_api_key=None)
        )
    )

    assert eventos[-1]["tipo"] == "fin"
    assert "modo básico" in eventos[-1]["respuesta"].lower()
    assert {"tipo": "proveedor", "proveedor": "reglas", "modelo": None} in eventos
