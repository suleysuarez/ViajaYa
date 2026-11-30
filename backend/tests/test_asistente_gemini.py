"""Orquestación de Gemini sin llamar a la API real."""

import asyncio
from types import SimpleNamespace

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

    def generate_content_stream(self, **kwargs):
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


def recolectar(servicio: GeminiService) -> list[dict]:
    async def correr() -> list[dict]:
        return [evento async for evento in servicio.stream([], None, 1)]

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

    assert [e["tipo"] for e in eventos] == ["token", "token", "fin"]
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
                FlujoFalso([lote_llamada("get_my_trips", {})]),
                FlujoFalso([lote_texto("No tienes viajes.")]),
            ]
        ),
    )

    eventos = recolectar(servicio)

    assert [e["tipo"] for e in eventos] == ["herramienta", "token", "fin"]
    assert eventos[0]["nombre"] == "get_my_trips"
    assert eventos[0]["estado"] == "ok"


def test_cuota_agotada_se_traduce_a_503() -> None:
    class ModelosConCuota(ModelosFalsos):
        def generate_content_stream(self, **kwargs):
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
        FlujoFalso([lote_llamada("get_my_trips", {})])
        for _ in range(gemini_service.MAX_RONDAS_HERRAMIENTAS)
    ]
    servicio = GeminiService(
        settings=Settings(gemini_api_key="clave"),
        client=cliente_falso(flujos),
    )

    with pytest.raises(GeminiError) as exc:
        recolectar(servicio)

    assert exc.value.status_code == 502
