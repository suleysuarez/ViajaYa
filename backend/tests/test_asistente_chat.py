"""Contrato HTTP del asistente: autenticación, SSE y CRUD de conversaciones.

Autor: Suley.
Modificado por: Suley.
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
    monkeypatch.setattr(
        limites_service,
        "consultar_tokens",
        lambda db, sol: {"usados_dia": 0, "limite_dia": 100},
    )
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


def test_chat_sin_configuracion_responde_con_reglas(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "fin"
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["modo_basico"] is True
    assert "modo básico" in secuencia[-1][1]["texto"].lower()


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


def test_chat_cae_a_reglas_si_gemini_falla(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod, "GeminiService", GeminiConError)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "fin"
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["modo_basico"] is True


class ReglasConError:
    async def stream(self, *_args):
        raise GeminiError(504, "sin respuesta")
        yield  # pragma: no cover


def test_chat_emite_error_si_modelo_y_reglas_fallan(cliente, monkeypatch) -> None:
    from app.services.asistente import provider_manager

    monkeypatch.setattr(router_mod, "GeminiService", GeminiConError)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(router_mod, "RulesService", ReglasConError)
    monkeypatch.setattr(provider_manager, "RulesService", ReglasConError)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "error"
    assert secuencia[-1][1]["codigo"] == "ProveedorNoDisponible"


def test_consultas_expone_respuesta_modelo_y_cupo(cliente) -> None:
    respuesta = cliente.post("/asistente/consultas", json={"mensaje": "¿mis viajes?"})

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["respuesta"] == "Tienes un viaje."
    assert cuerpo["origen"] == "modelo"
    assert cuerpo["modelo"] == router_mod.settings.gemini_model
    assert cuerpo["cupo"]["tipo"] == "REGISTRADO"
    assert cuerpo["aviso_privacidad"] == "No compartas datos personales con el asistente"
    assert ConversacionFalsa.ultimo is not None
    assert ConversacionFalsa.ultimo[1] == "Tienes un viaje."


def test_consultas_cae_a_reglas_y_no_consume_modelo(cliente, monkeypatch) -> None:
    intentos: list[str] = []
    monkeypatch.setattr(router_mod, "GeminiService", GeminiConError)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(
        limites_service,
        "registrar_intento_modelo",
        lambda *args, **kwargs: intentos.append(str(args)),
    )

    respuesta = cliente.post("/asistente/consultas", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["origen"] == "reglas"
    assert cuerpo["modelo"] is None
    assert intentos == []


def test_consultas_sin_claves_responde_con_reglas(cliente, monkeypatch) -> None:
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)

    respuesta = cliente.post("/asistente/consultas", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    assert respuesta.json()["origen"] == "reglas"


def test_consultas_reglas_precio_bucaramanga_con_sesion(cliente, monkeypatch) -> None:
    from app.services.asistente import rules_service

    monkeypatch.setattr(
        router_mod,
        "GeminiService",
        lambda *_args, **_kwargs: pytest.fail("La consulta directa de precio debe usar reglas."),
    )
    monkeypatch.setattr(
        limites_service,
        "verificar_presupuesto_tokens",
        lambda *_args: pytest.fail(
            "Una consulta por reglas no debe consumir presupuesto de modelo."
        ),
    )
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda _nombre, _args, _db, _id: {
            "ok": True,
            "datos": {
                "origen": None,
                "destino": "Bucaramanga",
                "viajes": [
                    {"id_viaje": 1, "origen": "Pamplona", "destino": "Bucaramanga",
                     "precio": 38000, "sillas_disponibles": 4},
                ],
                "cantidad": 1,
            },
        },
    )

    respuesta = cliente.post(
        "/asistente/consultas", json={"mensaje": "Precio a Bucaramanga"}
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["origen"] == "reglas"
    assert cuerpo["modo"] == cuerpo["cupo"]["modo"] == "basico"
    assert "Pamplona → Bucaramanga desde $38.000" in cuerpo["respuesta"]
    assert cuerpo["viajes_relacionados"][0]["id_viaje"] == 1
    assert cuerpo["sugerencias_seguimiento"]
    assert cuerpo["cupo"]["hora"]["restantes"] == 9


def test_consultas_reglas_precio_bucaramanga_sin_sesion(cliente, monkeypatch) -> None:
    from app.services.asistente import rules_service

    app.dependency_overrides[claims] = lambda: None
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", None)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(
        rules_service,
        "execute",
        lambda _nombre, _args, _db, _id: {
            "ok": True,
            "datos": {
                "origen": None,
                "destino": "Bucaramanga",
                "viajes": [
                    {"origen": "Pamplona", "destino": "Bucaramanga", "precio": 38000},
                ],
                "cantidad": 1,
            },
        },
    )

    respuesta = cliente.post(
        "/asistente/consultas", json={"mensaje": "Precio a Bucaramanga"}
    )

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["origen"] == "reglas"
    assert cuerpo["conversacion_id"] is None
    assert "Pamplona → Bucaramanga desde $38.000" in cuerpo["respuesta"]
    assert cuerpo["cupo"]["tipo"] == "VISITANTE"


def test_consultas_error_no_consume_cuota_ni_modelo(cliente, monkeypatch) -> None:
    from app.services.asistente import provider_manager

    liberadas: list[int] = []
    intentos: list[str] = []
    monkeypatch.setattr(router_mod, "GeminiService", GeminiConError)
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(provider_manager, "RulesService", ReglasConError)
    monkeypatch.setattr(
        limites_service, "liberar_reserva", lambda db, id_registro: liberadas.append(id_registro)
    )
    monkeypatch.setattr(
        limites_service,
        "registrar_intento_modelo",
        lambda *args, **kwargs: intentos.append(str(args)),
    )

    respuesta = cliente.post("/asistente/consultas", json={"mensaje": "hola"})

    assert respuesta.status_code == 502
    assert liberadas == [1]
    assert intentos == []
    assert ConversacionFalsa.ultimo is None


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


def test_chat_visitante_rechaza_tema_ajeno_sin_llamar_al_modelo(monkeypatch) -> None:
    app.dependency_overrides.clear()
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", "clave-de-prueba")
    monkeypatch.setattr(router_mod, "ConversationService", ConversacionFalsa)
    llamado = {"modelo": False}

    class GeminiEspia(GeminiFalso):
        async def stream(self, *args):
            llamado["modelo"] = True
            async for parte in super().stream(*args):
                yield parte

    monkeypatch.setattr(router_mod, "GeminiService", GeminiEspia)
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
    monkeypatch.setattr(
        limites_service,
        "consultar_tokens",
        lambda db, sol: {"usados_dia": 0, "limite_dia": 100},
    )
    ConversacionFalsa.ultimo = None

    respuesta = TestClient(app).post(
        "/asistente/chat", json={"mensaje": "¿Cómo hago una rutina de gimnasio?"}
    )

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    texto = secuencia[-1][1]["texto"]
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["mensaje_id"] is None
    assert "ViajaYa" in texto
    assert "gimnasio" not in texto.lower()
    assert "rutina" not in texto.lower()
    assert llamado["modelo"] is False
    assert ConversacionFalsa.ultimo is None
    app.dependency_overrides.clear()


def test_chat_registrado_rechazado_reserva_cupo_y_no_persiste(cliente, monkeypatch) -> None:
    reservas = {"total": 0}

    def reservar(db, sol):
        reservas["total"] += 1
        return (
            1,
            "basico",
            {
                "tipo": sol.tipo,
                "hora": {"usadas": 1, "limite": 10, "restantes": 9, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 20, "restantes": 19, "reinicia_en_segundos": 0},
                "modo": "basico",
            },
        )

    monkeypatch.setattr(limites_service, "verificar_y_reservar", reservar)
    ConversacionFalsa.ultimo = None

    respuesta = cliente.post(
        "/asistente/chat",
        json={"mensaje": "Dame una receta de pasta", "conversacion_id": 5},
    )

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][1]["origen"] == "reglas"
    assert secuencia[-1][1]["mensaje_id"] is None
    assert "ViajaYa" in secuencia[-1][1]["texto"]
    assert "receta" not in secuencia[-1][1]["texto"].lower()
    assert reservas["total"] == 1
    assert ConversacionFalsa.ultimo is None


def test_consultas_rechaza_tema_ajeno_sin_persistir(cliente) -> None:
    ConversacionFalsa.ultimo = None

    respuesta = cliente.post(
        "/asistente/consultas",
        json={"mensaje": "Escríbeme un programa en Python"},
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["origen"] == "reglas"
    assert datos["mensaje_id"] is None
    assert "ViajaYa" in datos["respuesta"]
    assert "python" not in datos["respuesta"].lower()
    assert ConversacionFalsa.ultimo is None


def test_chat_permite_consulta_de_viaje_valida(cliente) -> None:
    ConversacionFalsa.ultimo = None

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "Quiero planear un viaje"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][1]["origen"] == "modelo"
    assert secuencia[-1][1]["texto"] == "Tienes un viaje."
    assert ConversacionFalsa.ultimo is not None
