"""Orquestación de Gemini sin llamar a la API real.

Autor: Suley.
Tarea: Control de tokens y privacidad del asistente.
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.genai import errors as genai_errors
from google.genai import types

from app.core.config import Settings
from app.services.asistente import gemini_service
from app.services.asistente.gemini_service import GeminiError, GeminiService


class FlujoFalso:
    """Iterador asíncrono que imita generate_content_stream."""

    def __init__(self, lotes: list[list]) -> None:
        self._lotes = list(lotes)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self._lotes:
            raise StopAsyncIteration
        return self._lotes.pop(0)


class ModelosFalsos:
    def __init__(self, flujos: list[FlujoFalso]) -> None:
        self._flujos = list(flujos)
        self.llamadas = 0

    async def generate_content_stream(self, **kwargs):
        """Imita el SDK real: es ``async def`` y devuelve un iterador asíncrono."""
        self.llamadas += 1
        return self._flujos.pop(0)


def cliente_falso(flujos: list[FlujoFalso]) -> SimpleNamespace:
    return SimpleNamespace(aio=SimpleNamespace(models=ModelosFalsos(flujos)))


def lote_texto(texto: str) -> SimpleNamespace:
    parte = SimpleNamespace(text=texto, function_call=None)
    contenido = SimpleNamespace(parts=[parte])
    return SimpleNamespace(candidates=[SimpleNamespace(content=contenido)])


def lote_llamada(nombre: str, args: dict) -> SimpleNamespace:
    parte = SimpleNamespace(
        text=None,
        function_call=types.FunctionCall(name=nombre, args=args),
    )
    contenido = SimpleNamespace(parts=[parte])
    return SimpleNamespace(candidates=[SimpleNamespace(content=contenido)])


def recolectar(servicio: GeminiService, id_usuario: int | None = 1) -> list[dict]:
    async def correr() -> list[dict]:
        return [evento async for evento in servicio.stream([], None, id_usuario)]

    return asyncio.run(correr())


def test_sin_api_key_no_crea_cliente() -> None:
    with pytest.raises(GeminiError) as exc:
        GeminiService(settings=Settings(gemini_api_key=None))

    assert exc.value.status_code == 503


def test_stream_emite_texto_y_fin() -> None:
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave-de-prueba"),
        client=cliente_falso([FlujoFalso([lote_texto("Hola "), lote_texto("viajero")])]),
    )

    eventos = recolectar(servicio)

    assert [e["tipo"] for e in eventos] == ["token", "token", "uso", "fin"]
    assert eventos[-1]["respuesta"] == "Hola viajero"


def test_stream_ejecuta_herramientas_permitidas(monkeypatch) -> None:
    monkeypatch.setattr(
        gemini_service,
        "execute",
        lambda nombre, args, db, usuario: {"ok": True, "datos": []},
    )
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave-de-prueba"),
        client=cliente_falso(
            [
                FlujoFalso([
                    lote_llamada("search_routes", {"origen": "Bogotá", "destino": "Cali"})
                ]),
                FlujoFalso([lote_texto("No tienes viajes.")]),
            ]
        ),
    )

    eventos = recolectar(servicio)

    assert [e["tipo"] for e in eventos] == ["uso", "herramienta", "token", "uso", "fin"]
    assert eventos[1]["nombre"] == "search_routes"
    assert eventos[1]["estado"] == "ok"


def test_cuota_agotada_se_traduce_a_503() -> None:
    class ModelosConCuota(ModelosFalsos):
        async def generate_content_stream(self, **kwargs):
            raise genai_errors.APIError(429, {"error": {"message": "quota"}})

    cliente = SimpleNamespace(
        aio=SimpleNamespace(models=ModelosConCuota([])),
    )
    servicio = GeminiService(settings=Settings(gemini_api_key="clave"), client=cliente)

    with pytest.raises(GeminiError) as exc:
        recolectar(servicio)

    assert exc.value.status_code == 503


def test_demasiadas_rondas_de_herramientas(monkeypatch) -> None:
    monkeypatch.setattr(
        gemini_service,
        "execute",
        lambda nombre, args, db, usuario: {"ok": True, "datos": []},
    )
    flujos = [
        FlujoFalso([lote_llamada("search_routes", {"origen": "Bogotá", "destino": "Cali"})])
        for _ in range(gemini_service.MAX_RONDAS_HERRAMIENTAS)
    ]
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave"),
        client=cliente_falso(flujos),
    )

    with pytest.raises(GeminiError) as exc:
        recolectar(servicio)

    assert exc.value.status_code == 502



def test_configuracion_gemini_excluye_herramientas_personales() -> None:
    servicio = GeminiService(settings=Settings(gemini_api_key="clave"), client=object())
    config = servicio._config(id_usuario=10)
    nombres = {
        declaracion.name
        for herramienta in config.tools
        for declaracion in herramienta.function_declarations
    }
    assert nombres == {
        "search_routes",
        "get_cancellation_policy",
        "get_payment_methods",
        "buscar_viajes",
    }
    assert config.max_output_tokens == 600


def test_recorte_contexto_preserva_mensaje_actual_y_limita_historial() -> None:
    configuracion = Settings(
        gemini_api_key="clave",
        asistente_max_tokens_entrada_publico=350,
    )
    servicio = GeminiService(settings=configuracion, client=object())
    historial = [
        {"role": "user", "parts": [{"text": "ANTIGUO " * 300}]},
        {"role": "model", "parts": [{"text": "RESPUESTA " * 300}]},
        {"role": "user", "parts": [{"text": "PREGUNTA ACTUAL"}]},
    ]
    contenidos, estimados = servicio._limitar_contenidos(historial, None)
    assert contenidos[-1]["parts"][0]["text"] == "PREGUNTA ACTUAL"
    assert estimados <= 350



def test_registra_tokens_reales_del_sdk() -> None:
    chunk = lote_texto("respuesta")
    chunk.usage_metadata = SimpleNamespace(
        prompt_token_count=123,
        candidates_token_count=17,
    )
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave"),
        client=cliente_falso([FlujoFalso([chunk])]),
    )

    eventos = recolectar(servicio)
    uso = next(evento for evento in eventos if evento["tipo"] == "uso")

    assert uso == {"tipo": "uso", "tokens_entrada": 123, "tokens_salida": 17}


def test_configuracion_publica_respeta_tokens_de_salida() -> None:
    servicio = GeminiService(settings=Settings(gemini_api_key="clave"), client=object())
    assert servicio._config(id_usuario=None).max_output_tokens == 400



def test_herramienta_personal_no_se_ejecuta_ni_se_envia_a_gemini(monkeypatch) -> None:
    ejecutar = Mock()
    monkeypatch.setattr(gemini_service, "execute", ejecutar)
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave"),
        client=cliente_falso(
            [
                FlujoFalso([lote_llamada("get_my_trips", {})]),
                FlujoFalso([lote_texto("Consulta tus viajes en la sección Mis viajes.")]),
            ]
        ),
    )

    eventos = recolectar(servicio, id_usuario=None)
    herramienta = next(evento for evento in eventos if evento["tipo"] == "herramienta")

    assert herramienta["nombre"] == "get_my_trips"
    assert herramienta["estado"] == "error"
    ejecutar.assert_not_called()
