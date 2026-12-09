"""Pruebas de seguridad HTTP en desarrollo y producción para M9."""

from importlib import reload

import pytest
from fastapi import Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app.main as main_module
from app.core.config import Settings, settings
from app.core.database import conexion
from app.services.programacion import ruta_service

CABECERAS_ESPERADAS = {
    "X-Content-Type-Options": "nosniff",
    "Strict-Transport-Security": "max-age=31536000",
    "Content-Security-Policy": (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
}
ORIGEN_FRONTEND = "https://viaja-ya-ten.vercel.app"


@pytest.fixture
def crear_cliente():
    entorno_original = settings.app_env
    database_original = settings.database_url
    cors_original = settings.cors_origins

    def crear(entorno):
        settings.app_env = entorno
        settings.database_url = None
        settings.cors_origins = "http://localhost:5173"

        modulo = reload(main_module)

        return TestClient(
            modulo.app,
            base_url="https://testserver",
        )

    yield crear

    settings.app_env = entorno_original
    settings.database_url = database_original
    settings.cors_origins = cors_original

    reload(main_module)


def verificar_cabeceras(respuesta):
    for nombre, valor in CABECERAS_ESPERADAS.items():
        assert respuesta.headers.get(nombre) == valor


@pytest.mark.parametrize(
    "entorno,esperado",
    [
        ("development", False),
        ("production", True),
    ],
)
def test_configuracion_entorno(entorno, esperado):
    configuracion = Settings(
        app_env=entorno,
        _env_file=None,
    )

    assert configuracion.is_production is esperado


def test_rechaza_entorno_desconocido():
    with pytest.raises(ValidationError):
        Settings(
            app_env="invalido",
            _env_file=None,
        )


def test_origenes_cors_incluyen_frontend_local_y_configurados():
    configuracion = Settings(
        cors_origins="https://otro-cliente.example, *, http://localhost:3000",
        clerk_authorized_parties=[],
        _env_file=None,
    )

    assert ORIGEN_FRONTEND in configuracion.allowed_origins
    assert "http://localhost:5173" in configuracion.allowed_origins
    assert "https://otro-cliente.example" in configuracion.allowed_origins
    assert "http://localhost:3000" in configuracion.allowed_origins
    assert "*" not in configuracion.allowed_origins


@pytest.mark.parametrize(
    "ruta",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_documentacion_disponible_desarrollo(crear_cliente, ruta):
    with crear_cliente("development") as cliente:
        respuesta = cliente.get(ruta)

    assert respuesta.status_code == 200


@pytest.mark.parametrize(
    "ruta",
    [
        "/docs",
        "/redoc",
        "/openapi.json",
        "/docs/oauth2-redirect",
    ],
)
def test_documentacion_deshabilitada_produccion(crear_cliente, ruta):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get(ruta)

    assert respuesta.status_code == 404

    verificar_cabeceras(respuesta)


@pytest.mark.parametrize(
    "entorno",
    ["development", "production"],
)
def test_health_disponible(crear_cliente, entorno):
    with crear_cliente(entorno) as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok"}


@pytest.mark.parametrize(
    "cabecera,valor",
    list(CABECERAS_ESPERADAS.items()),
)
def test_cabeceras_produccion(crear_cliente, cabecera, valor):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get("/health")

    assert respuesta.headers.get(cabecera) == valor


def test_desarrollo_sin_cabeceras_restrictivas(
    crear_cliente,
):
    with crear_cliente("development") as cliente:
        respuesta = cliente.get("/docs")

    assert respuesta.status_code == 200

    for cabecera in CABECERAS_ESPERADAS:
        assert cabecera not in respuesta.headers


def test_cabeceras_en_respuesta_404(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get("/ruta-inexistente")

    assert respuesta.status_code == 404

    verificar_cabeceras(respuesta)


def test_cabeceras_en_respuesta_405(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.post("/health")

    assert respuesta.status_code == 405

    verificar_cabeceras(respuesta)


def test_cors_origen_permitido(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get(
            "/health",
            headers={
                "Origin": "http://localhost:5173",
            },
        )

    assert respuesta.status_code == 200

    assert respuesta.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"

    verificar_cabeceras(respuesta)


def test_cors_origen_vercel_permitido(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get(
            "/health",
            headers={"Origin": ORIGEN_FRONTEND},
        )

    assert respuesta.status_code == 200
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND


def test_cors_post_con_token_autorizacion(crear_cliente):
    cliente_original = crear_cliente("production")

    @cliente_original.app.post("/prueba-cors-autorizacion")
    def comprobar_autorizacion(authorization: str = Header()):
        return {"authorization": authorization}

    with cliente_original as cliente:
        respuesta = cliente.post(
            "/prueba-cors-autorizacion",
            headers={
                "Origin": ORIGEN_FRONTEND,
                "Authorization": "Bearer token-de-prueba",
            },
        )

    assert respuesta.status_code == 200
    assert respuesta.json() == {"authorization": "Bearer token-de-prueba"}
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND


def test_cors_consulta_rutas_programacion(crear_cliente, monkeypatch):
    cliente_original = crear_cliente("production")
    cliente_original.app.dependency_overrides[conexion] = lambda: object()
    monkeypatch.setattr(ruta_service, "listar_rutas", lambda *args: [])

    with cliente_original as cliente:
        respuesta = cliente.get(
            "/programacion/rutas",
            params={"size": 100, "page": 1},
            headers={"Origin": ORIGEN_FRONTEND},
        )

    assert respuesta.status_code == 200
    assert respuesta.json() == []
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND


def test_cors_origen_no_permitido(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.get(
            "/health",
            headers={
                "Origin": "https://origen-no-permitido.example",
            },
        )

    assert respuesta.status_code == 200

    assert "Access-Control-Allow-Origin" not in respuesta.headers

    verificar_cabeceras(respuesta)


def test_cors_preflight(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.options(
            "/programacion/rutas",
            headers={
                "Origin": ORIGEN_FRONTEND,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )

    assert respuesta.status_code == 200
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND
    allowed_methods = set(respuesta.headers["Access-Control-Allow-Methods"].split(", "))
    assert {"GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"} <= allowed_methods
    assert "authorization" in respuesta.headers["Access-Control-Allow-Headers"].lower()
    assert "content-type" in respuesta.headers["Access-Control-Allow-Headers"].lower()
    assert "Access-Control-Allow-Credentials" not in respuesta.headers

    verificar_cabeceras(respuesta)


def test_cors_preflight_rechazado(crear_cliente):
    with crear_cliente("production") as cliente:
        respuesta = cliente.options(
            "/health",
            headers={
                "Origin": "https://origen-no-permitido.example",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert respuesta.status_code == 400

    verificar_cabeceras(respuesta)


def test_cabeceras_en_error_interno_500(crear_cliente):
    cliente_original = crear_cliente("production")

    @cliente_original.app.get("/prueba-error-interno")
    def generar_error():
        raise RuntimeError("Informacion interna confidencial")

    with TestClient(
        cliente_original.app,
        base_url="https://testserver",
        raise_server_exceptions=False,
    ) as cliente:
        respuesta = cliente.get(
            "/prueba-error-interno",
            headers={"Origin": ORIGEN_FRONTEND},
        )

    assert respuesta.status_code == 500
    assert respuesta.text == "Internal Server Error"
    assert "Informacion interna confidencial" not in respuesta.text
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND

    verificar_cabeceras(respuesta)


def test_cabeceras_en_error_401(crear_cliente):
    cliente_original = crear_cliente("production")

    @cliente_original.app.get("/prueba-error-autenticacion")
    def generar_error():
        raise HTTPException(401, "No autenticado")

    with cliente_original as cliente:
        respuesta = cliente.get(
            "/prueba-error-autenticacion",
            headers={"Origin": ORIGEN_FRONTEND},
        )

    assert respuesta.status_code == 401
    assert respuesta.headers["Access-Control-Allow-Origin"] == ORIGEN_FRONTEND

    verificar_cabeceras(respuesta)


def test_cabeceras_en_error_422(crear_cliente):
    cliente_original = crear_cliente("production")

    @cliente_original.app.get("/prueba-validacion")
    def validar(numero: int):
        return {"numero": numero}

    with cliente_original as cliente:
        respuesta = cliente.get(
            "/prueba-validacion",
            params={"numero": "invalido"},
        )

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "PeticionInvalida"

    verificar_cabeceras(respuesta)


def test_error_interno_desarrollo(crear_cliente):
    cliente_original = crear_cliente("development")

    @cliente_original.app.get("/prueba-error-interno")
    def generar_error():
        raise RuntimeError("Error de prueba")

    with TestClient(
        cliente_original.app,
        base_url="https://testserver",
        raise_server_exceptions=False,
    ) as cliente:
        respuesta = cliente.get("/prueba-error-interno")

    assert respuesta.status_code == 500

    for cabecera in CABECERAS_ESPERADAS:
        assert cabecera not in respuesta.headers
