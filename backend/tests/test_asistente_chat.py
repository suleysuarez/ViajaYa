"""Contrato HTTP del asistente: autenticación, SSE y CRUD de conversaciones.

Autor: Suley.
Tarea: Historial de chats y control de tokens.
"""

import json
from datetime import datetime
from unittest.mock import MagicMock, Mock

import pytest
from fastapi.testclient import TestClient

from app.core.clerk import claims, required_claims, usuario
from app.main import app
from app.routers import asistente as router_mod
from app.routers.programacion.viajes import conexion
from app.services.asistente import limites_service
from app.services.asistente.gemini_service import GeminiError

AHORA = datetime(2026, 1, 1, 12, 0, 0)


class ConversacionFalsa:
    """Reemplaza el servicio real sin tocar PostgreSQL."""

    ultimo: tuple | None = None
    eliminado: int | None = None
    cupo: tuple | None = None
    origen_siguiente: str = "modelo"

    def __init__(self, db, id_usuario: int | None) -> None:
        self.db = db
        self.id_usuario = id_usuario

    def verificar_cupo(self, sub: str, limite: int) -> None:
        ConversacionFalsa.cupo = (sub, limite)

    def resolver_origen(self, sub: str | None, clave_publica: str = "p:anonimo") -> str:
        ConversacionFalsa.cupo = (
            sub,
            router_mod.settings.asistente_limite_registrado if sub else clave_publica,
        )
        return ConversacionFalsa.origen_siguiente

    def preparar(self, mensaje: str, id_conversacion: int | None):
        return 5, [{"role": "user", "parts": [{"text": mensaje}]}]

    def guardar_respuesta(
        self, id_conversacion: int, contenido: str, metadatos: dict,
        tokens_entrada: int = 0, tokens_salida: int = 0,
        modelo: str | None = None, origen: str | None = None,
    ):
        ConversacionFalsa.ultimo = (
            id_conversacion, contenido, metadatos, tokens_entrada,
            tokens_salida, modelo, origen,
        )
        return {"id_mensaje": 99}

    def listar(self, limit: int = 20, offset: int = 0):
        return [
            {
                "id_conversacion": 5,
                "titulo": "Mis viajes",
                "creado_en": AHORA,
                "actualizado_en": AHORA,
            }
        ]

    def crear(self):
        return {
            "id_conversacion": 6,
            "titulo": None,
            "creado_en": AHORA,
            "actualizado_en": AHORA,
        }

    def obtener(self, id_conversacion: int):
        if id_conversacion != 5:
            from fastapi import HTTPException

            raise HTTPException(404, "Registro no encontrado.")
        return {"id_conversacion": 5}

    def mensajes(self, id_conversacion: int):
        self.obtener(id_conversacion)
        return [
            {
                "id_mensaje": 1,
                "rol": "USUARIO",
                "contenido": "hola",
                "creado_en": AHORA,
                "metadatos": {},
            }
        ]

    def eliminar(self, id_conversacion: int) -> None:
        ConversacionFalsa.eliminado = id_conversacion

    def eliminar_todas(self) -> int:
        ConversacionFalsa.eliminado = -1
        return 1


class GeminiFalso:
    eventos = [
        {"tipo": "token", "texto": "Tienes "},
        {"tipo": "token", "texto": "un viaje."},
        {"tipo": "herramienta", "nombre": "search_routes", "estado": "ok"},
        {"tipo": "fin", "respuesta": "Tienes un viaje."},
    ]

    def __init__(self) -> None:
        pass

    async def stream(self, historial, db, id_usuario):
        for evento in self.eventos:
            yield evento


class GeminiConError(GeminiFalso):
    async def stream(self, historial, db, id_usuario):
        raise GeminiError(502, "El proveedor de IA no está disponible.")
        yield  # pragma: no cover


@pytest.fixture
def cliente(monkeypatch) -> TestClient:
    user_data = {
        "id_usuario": 1,
        "clerk_user_id": "user_test",
        "rol": "CLIENTE",
    }
    app.dependency_overrides[claims] = lambda: {"sub": "user_test"}
    app.dependency_overrides[required_claims] = lambda: {"sub": "user_test"}
    app.dependency_overrides[usuario] = lambda: user_data
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(
        router_mod.auth_service, "obtener_o_crear_usuario", lambda db, info: user_data
    )
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", "clave-de-prueba")
    monkeypatch.setattr(router_mod, "ConversationService", ConversacionFalsa)
    monkeypatch.setattr(router_mod, "GeminiService", GeminiFalso)
    monkeypatch.setattr(
        limites_service,
        "verificar_y_reservar",
        lambda db, sol: (
            1,
            "basico" if ConversacionFalsa.origen_siguiente == "reglas" else "modelo",
            {
                "tipo": sol.tipo,
                "hora": {"usadas": 1, "limite": 10, "restantes": 9, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 20, "restantes": 19, "reinicia_en_segundos": 0},
                "modo": "basico" if ConversacionFalsa.origen_siguiente == "reglas" else "modelo",
            },
        ),
    )
    monkeypatch.setattr(limites_service, "registrar_intento_modelo", lambda *args, **kwargs: None)
    monkeypatch.setattr(limites_service, "verificar_presupuesto_tokens", lambda *args: "modelo")
    monkeypatch.setattr(limites_service, "registrar_consumo_tokens", lambda *args: None)
    monkeypatch.setattr(router_mod, "sesion_stream", lambda: MagicMock())
    ConversacionFalsa.ultimo = None
    ConversacionFalsa.eliminado = None
    ConversacionFalsa.cupo = None
    ConversacionFalsa.origen_siguiente = "modelo"
    yield TestClient(app)
    app.dependency_overrides.clear()


def eventos(texto: str) -> list[tuple[str, dict]]:
    resultado = []
    for bloque in texto.split("\n\n"):
        if not bloque.strip():
            continue
        nombre = ""
        datos = ""
        for linea in bloque.splitlines():
            if linea.startswith("event: "):
                nombre = linea[7:]
            elif linea.startswith("data: "):
                datos = linea[6:]
        resultado.append((nombre, json.loads(datos)))
    return resultado


def test_conversaciones_sin_token_exige_sesion() -> None:
    app.dependency_overrides.clear()
    respuesta = TestClient(app).get("/asistente/conversaciones")

    assert respuesta.status_code == 401


def test_chat_visitante_sin_token_usa_modelo(monkeypatch) -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", "clave-de-prueba")
    monkeypatch.setattr(router_mod, "ConversationService", ConversacionFalsa)
    monkeypatch.setattr(router_mod, "GeminiService", GeminiFalso)
    monkeypatch.setattr(
        limites_service,
        "verificar_y_reservar",
        lambda db, sol: (
            1,
            "modelo",
            {
                "tipo": "VISITANTE",
                "hora": {"usadas": 1, "limite": 2, "restantes": 1, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 7, "restantes": 6, "reinicia_en_segundos": 0},
                "modo": "modelo",
            },
        ),
    )
    monkeypatch.setattr(limites_service, "registrar_intento_modelo", lambda *args, **kwargs: None)
    monkeypatch.setattr(limites_service, "verificar_presupuesto_tokens", lambda *args: "modelo")
    monkeypatch.setattr(limites_service, "registrar_consumo_tokens", lambda *args: None)
    ConversacionFalsa.origen_siguiente = "modelo"
    ConversacionFalsa.ultimo = None

    respuesta = TestClient(app).post(
        "/asistente/chat",
        json={"mensaje": "hola", "conversacion_id": 99},
    )

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[0][1]["conversacion_id"] is None
    assert secuencia[0][1]["origen"] == "modelo"
    assert secuencia[0][1]["modo_basico"] is False
    assert secuencia[0][1]["aviso_privacidad"] == "No compartas datos personales con el asistente"
    assert secuencia[-1][1]["mensaje_id"] is None
    assert secuencia[-1][1]["origen"] == "modelo"
    assert secuencia[-1][1]["modo_basico"] is False
    assert ConversacionFalsa.ultimo is None
    app.dependency_overrides.clear()


def test_chat_visitante_en_modo_basico_usa_reglas(monkeypatch) -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(router_mod, "ConversationService", ConversacionFalsa)
    monkeypatch.setattr(
        limites_service,
        "verificar_y_reservar",
        lambda db, sol: (
            1,
            "basico",
            {
                "tipo": "VISITANTE",
                "hora": {"usadas": 1, "limite": 2, "restantes": 1, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 7, "restantes": 6, "reinicia_en_segundos": 0},
                "modo": "basico",
            },
        ),
    )
    ConversacionFalsa.origen_siguiente = "reglas"

    respuesta = TestClient(app).post(
        "/asistente/chat",
        json={"mensaje": "¿Cuál es la política de cancelación?"},
    )

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[0][1]["conversacion_id"] is None
    assert secuencia[0][1]["origen"] == "reglas"
    assert secuencia[0][1]["modo_basico"] is True
    assert secuencia[0][1]["aviso_privacidad"] == "No compartas datos personales con el asistente"
    assert secuencia[-1][0] == "fin"
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["modo_basico"] is True
    assert "reembolso" in secuencia[-1][1]["texto"].lower()
    app.dependency_overrides.clear()


def test_chat_registrado_en_modo_basico_persiste_origen_reglas(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    ConversacionFalsa.origen_siguiente = "reglas"

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "¿Qué métodos de pago aceptan?"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[0][1]["origen"] == "reglas"
    assert secuencia[0][1]["modo_basico"] is True
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["modo_basico"] is True
    assert ConversacionFalsa.ultimo is not None
    assert ConversacionFalsa.ultimo[2]["origen"] == "reglas"
    assert ConversacionFalsa.ultimo[2]["modo_basico"] is True


def test_chat_sin_configuracion_responde_503(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 503


def test_chat_transmite_eventos_sse(cliente) -> None:
    respuesta = cliente.post("/asistente/chat", json={"mensaje": "¿mis viajes?"})

    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("text/event-stream")
    secuencia = eventos(respuesta.text)
    assert [nombre for nombre, _ in secuencia] == [
        "inicio",
        "token",
        "token",
        "herramienta",
        "fin",
    ]
    assert secuencia[0][1]["conversacion_id"] == 5
    assert secuencia[-1][1]["mensaje_id"] == 99
    assert ConversacionFalsa.ultimo is not None
    assert ConversacionFalsa.ultimo[0] == 5
    assert ConversacionFalsa.ultimo[1] == "Tienes un viaje."
    assert ConversacionFalsa.ultimo[2]["herramientas"] == [
        {"nombre": "search_routes", "estado": "ok"}
    ]


def test_chat_traduce_error_de_gemini_a_evento(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod, "GeminiService", GeminiConError)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(
        router_mod.settings,
        "gemini_fallback_model",
        router_mod.settings.gemini_model,
    )

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "error"
    assert secuencia[-1][1]["codigo"] == "ProveedorNoDisponible"


def test_listar_conversaciones(cliente) -> None:
    respuesta = cliente.get("/asistente/conversaciones")

    assert respuesta.status_code == 200
    assert respuesta.json()[0]["id_conversacion"] == 5


def test_crear_conversacion(cliente) -> None:
    respuesta = cliente.post("/asistente/conversaciones")

    assert respuesta.status_code == 201
    assert respuesta.json()["id_conversacion"] == 6


def test_obtener_conversacion_propia(cliente) -> None:
    respuesta = cliente.get("/asistente/conversaciones/5")

    assert respuesta.status_code == 200
    assert respuesta.json()[0]["rol"] == "USUARIO"


def test_obtener_conversacion_ajena_responde_404(cliente) -> None:
    respuesta = cliente.get("/asistente/conversaciones/9")

    assert respuesta.status_code == 404


def test_eliminar_conversacion_propia(cliente) -> None:
    respuesta = cliente.delete("/asistente/conversaciones/5")

    assert respuesta.status_code == 204
    assert ConversacionFalsa.eliminado == 5



def test_eliminar_todas_las_conversaciones(cliente) -> None:
    respuesta = cliente.delete("/asistente/conversaciones")
    assert respuesta.status_code == 204
    assert ConversacionFalsa.eliminado == -1


def test_visitante_no_persiste_historial(cliente, monkeypatch) -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", "clave-de-prueba")
    monkeypatch.setattr(router_mod, "GeminiService", GeminiFalso)
    monkeypatch.setattr(
        limites_service,
        "verificar_y_reservar",
        lambda db, sol: (
            1, "modelo",
            {
                "tipo": "VISITANTE",
                "hora": {"usadas": 1, "limite": 2, "restantes": 1, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 7, "restantes": 6, "reinicia_en_segundos": 0},
                "modo": "modelo",
            },
        ),
    )
    monkeypatch.setattr(limites_service, "registrar_intento_modelo", lambda *args, **kwargs: None)
    monkeypatch.setattr(limites_service, "verificar_presupuesto_tokens", lambda *args: "modelo")
    monkeypatch.setattr(limites_service, "registrar_consumo_tokens", lambda *args: None)
    ConversacionFalsa.ultimo = None

    respuesta = TestClient(app).post(
        "/asistente/chat",
        json={
            "mensaje": "¿Qué rutas hay?",
            "historial": [{"role": "user", "texto": "Busco un viaje"}],
            "conversacion_id": 123,
        },
    )
    assert respuesta.status_code == 200
    assert ConversacionFalsa.ultimo is None
    app.dependency_overrides.clear()
