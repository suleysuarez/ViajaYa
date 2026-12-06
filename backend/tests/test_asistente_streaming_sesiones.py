"""Ciclo de vida de las sesiones SQLAlchemy durante el streaming del asistente.

Estas pruebas reproducen el cierre temprano de la dependencia ``conexion`` que
provocaba ``ResourceClosedError: This Connection is closed`` en
``/asistente/chat``.
"""

import json
from contextlib import contextmanager
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import ResourceClosedError

from app.core import database
from app.core.clerk import claims, required_claims, usuario
from app.main import app
from app.routers import asistente as router_mod
from app.routers.programacion.viajes import conexion
from app.services.asistente import limites_service, tool_runner
from app.services.asistente.sesiones import SesionBajoDemanda


class ConversacionFalsa:
    """Registra en qué sesión se intentó guardar el historial."""

    db_usado = None
    ultimo: tuple | None = None

    def __init__(self, db, id_usuario: int | None) -> None:
        self.db = db
        self.id_usuario = id_usuario

    def preparar(self, mensaje: str, id_conversacion: int | None):
        return 5, [{"role": "user", "parts": [{"text": mensaje}]}]

    def guardar_respuesta(
        self,
        id_conversacion: int,
        contenido: str,
        metadatos: dict,
        tokens_entrada: int = 0,
        tokens_salida: int = 0,
        modelo: str | None = None,
        origen: str | None = None,
    ):
        ConversacionFalsa.db_usado = self.db
        ConversacionFalsa.ultimo = (
            id_conversacion,
            contenido,
            metadatos,
            tokens_entrada,
            tokens_salida,
            modelo,
            origen,
        )
        return {"id_mensaje": 99}


class GeminiFalso:
    """Emite consumo y fin para ejercitar todas las escrituras."""

    def __init__(self) -> None:
        pass

    async def stream(self, historial, db, id_usuario):
        yield {"tipo": "uso", "tokens_entrada": 10, "tokens_salida": 2}
        yield {"tipo": "token", "texto": "hola"}
        yield {"tipo": "fin", "respuesta": "hola"}


class SesionGrabada:
    """Context manager que registra su apertura y cierre."""

    def __init__(self, db, fallar: bool = False) -> None:
        self.db = db
        self.fallar = fallar
        self.cerrada = False

    def __enter__(self):
        if self.fallar:
            self.cerrada = True
            raise ResourceClosedError("This Connection is closed")
        return self.db

    def __exit__(self, *exc) -> bool:
        self.cerrada = True
        return False


class FabricaGrabada:
    """Fábrica de sesiones que cuenta cuántas se abren y si se cierran."""

    def __init__(self, fallar_primeras: int = 0) -> None:
        self.sesiones: list[SesionGrabada] = []
        self.fallar_primeras = fallar_primeras

    def __call__(self) -> SesionGrabada:
        sesion = SesionGrabada(
            Mock(), fallar=len(self.sesiones) < self.fallar_primeras
        )
        self.sesiones.append(sesion)
        return sesion


class ConexionCerrada:
    """Simula la conexión del request después de que FastAPI cerró el contexto."""

    def execute(self, *_args, **_kwargs):
        raise ResourceClosedError("This Connection is closed")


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
    app.dependency_overrides[conexion] = lambda: ConexionCerrada()
    monkeypatch.setattr(
        router_mod.auth_service, "obtener_o_crear_usuario", lambda db, info: user_data
    )
    monkeypatch.setattr(router_mod.settings, "gemini_api_key", "clave-de-prueba")
    monkeypatch.setattr(router_mod.settings, "groq_api_key", None)
    monkeypatch.setattr(
        router_mod.settings,
        "gemini_fallback_model",
        router_mod.settings.gemini_model,
    )
    monkeypatch.setattr(router_mod, "ConversationService", ConversacionFalsa)
    monkeypatch.setattr(router_mod, "GeminiService", GeminiFalso)
    monkeypatch.setattr(
        limites_service,
        "verificar_y_reservar",
        lambda db, sol: (
            7,
            "modelo",
            {
                "tipo": sol.tipo,
                "hora": {"usadas": 1, "limite": 10, "restantes": 9, "reinicia_en_segundos": 0},
                "dia": {"usadas": 1, "limite": 20, "restantes": 19, "reinicia_en_segundos": 0},
                "modo": "modelo",
            },
        ),
    )
    monkeypatch.setattr(limites_service, "verificar_presupuesto_tokens", lambda *args: "modelo")
    ConversacionFalsa.db_usado = None
    ConversacionFalsa.ultimo = None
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


def test_el_stream_usa_sesiones_independientes_y_las_cierra(
    cliente, monkeypatch
) -> None:
    fabrica = FabricaGrabada()
    registros: list[tuple[str, object]] = []

    def registrar_intento(db, solicitante, modelo, id_registro_base=None):
        registros.append(("intento", db))

    def registrar_tokens(db, id_registro, entrada, salida):
        registros.append(("tokens", db))

    monkeypatch.setattr(router_mod, "sesion_stream", fabrica)
    monkeypatch.setattr(limites_service, "registrar_intento_modelo", registrar_intento)
    monkeypatch.setattr(limites_service, "registrar_consumo_tokens", registrar_tokens)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "fin"
    assert secuencia[-1][1]["mensaje_id"] == 99

    # Intento, consumo de tokens e historial abren sesiones distintas.
    assert [tipo for tipo, _ in registros] == ["intento", "tokens"]
    assert len(fabrica.sesiones) >= 3
    sesiones_db = [sesion.db for sesion in fabrica.sesiones]
    assert all(sesion.cerrada for sesion in fabrica.sesiones)
    assert len({id(db) for db in sesiones_db}) == len(sesiones_db)
    assert all(db in sesiones_db for _, db in registros)
    assert ConversacionFalsa.db_usado in sesiones_db


def test_un_fallo_al_registrar_estadisticas_no_interrumpe_el_stream(
    cliente, monkeypatch, caplog
) -> None:
    # Las dos primeras sesiones (intento y tokens) fallan; el historial sí abre.
    fabrica = FabricaGrabada(fallar_primeras=2)
    monkeypatch.setattr(router_mod, "sesion_stream", fabrica)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert [nombre for nombre, _ in secuencia] == ["inicio", "token", "fin"]
    assert secuencia[-1][1]["mensaje_id"] == 99
    assert secuencia[-1][1]["texto"] == "hola"
    assert "No se pudo registrar" in caplog.text
    assert all(sesion.cerrada for sesion in fabrica.sesiones)


def test_un_fallo_del_historial_no_interrumpe_el_stream(cliente, monkeypatch) -> None:
    fabrica = FabricaGrabada(fallar_primeras=100)
    monkeypatch.setattr(router_mod, "sesion_stream", fabrica)

    respuesta = cliente.post("/asistente/chat", json={"mensaje": "hola"})

    assert respuesta.status_code == 200
    secuencia = eventos(respuesta.text)
    assert secuencia[-1][0] == "fin"
    assert secuencia[-1][1]["mensaje_id"] is None
    assert secuencia[-1][1]["texto"] == "hola"
    assert ConversacionFalsa.db_usado is None
    assert all(sesion.cerrada for sesion in fabrica.sesiones)


def test_cada_herramienta_abre_y_cierra_su_propia_sesion(monkeypatch) -> None:
    fabrica = FabricaGrabada()
    db = SesionBajoDemanda(fabrica)
    conexiones_usadas: list[object] = []

    def buscar(conexion, args):
        conexiones_usadas.append(conexion)
        return {"viajes": []}

    monkeypatch.setattr(tool_runner, "_buscar_rutas", buscar)

    primero = tool_runner.execute(
        "search_routes", {"origen": "A", "destino": "B"}, db, None
    )
    segundo = tool_runner.execute(
        "search_routes", {"origen": "A", "destino": "B"}, db, None
    )

    assert primero["ok"] is True and segundo["ok"] is True
    assert len(fabrica.sesiones) == 2
    assert conexiones_usadas[0] is fabrica.sesiones[0].db
    assert conexiones_usadas[1] is fabrica.sesiones[1].db
    assert all(sesion.cerrada for sesion in fabrica.sesiones)


def test_herramienta_estatica_no_abre_sesion(monkeypatch) -> None:
    fabrica = FabricaGrabada()
    db = SesionBajoDemanda(fabrica)

    resultado = tool_runner.execute("get_cancellation_policy", {}, db, None)

    assert resultado["ok"] is True
    assert fabrica.sesiones == []


def test_sesion_cierra_la_conexion_aunque_falle_la_operacion(monkeypatch) -> None:
    eventos_motor: list[str] = []

    class MotorFalso:
        @contextmanager
        def begin(self):
            eventos_motor.append("abierta")
            try:
                yield "conexion"
            finally:
                eventos_motor.append("cerrada")

    monkeypatch.setattr(database, "motor", lambda: MotorFalso())
    monkeypatch.setattr(database.settings, "database_url", "postgresql://prueba")

    with pytest.raises(RuntimeError):
        with database.sesion() as db:
            assert db == "conexion"
            raise RuntimeError("fallo simulado")

    assert eventos_motor == ["abierta", "cerrada"]
