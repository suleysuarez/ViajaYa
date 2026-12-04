"""Pruebas del contrato HTTP de autenticación para M4."""

from unittest.mock import MagicMock, Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.clerk import required_claims
from app.core.database import conexion
from app.core.exceptions import error_controlado
from app.repositories.acceso import usuario as repo
from app.routers.acceso import router

USUARIO = {
    "id_usuario": 1,
    "clerk_user_id": "user_original",
    "correo": "cliente@example.com",
    "nombre": "Cliente",
    "apellido": "Prueba",
    "rol": "CLIENTE",
    "puntos_acumulados": 0,
}


@pytest.fixture
def api():
    app = FastAPI()
    app.include_router(router)
    app.add_exception_handler(HTTPException, error_controlado)

    db = MagicMock()

    app.dependency_overrides[conexion] = lambda: db

    with TestClient(app) as cliente:
        yield app, cliente


@pytest.mark.parametrize(
    "correo",
    [
        "cliente@example.com",
        "CLIENTE@EXAMPLE.COM",
        " cliente@example.com ",
    ],
)
def test_api_correo_duplicado(api, monkeypatch, correo):
    app, cliente = api

    app.dependency_overrides[required_claims] = lambda: {
        "sub": "user_otro",
        "email": correo,
    }

    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))
    monkeypatch.setattr(repo, "obtener_por_correo", Mock(return_value=USUARIO))

    crear = Mock()
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    respuesta = cliente.get("/acceso/me")

    assert respuesta.status_code == 409

    assert respuesta.json() == {
        "detail": ("El correo electrónico ya está asociado a otra identidad de Clerk.")
    }

    crear.assert_not_called()


def test_api_identidad_original(api, monkeypatch):
    app, cliente = api

    app.dependency_overrides[required_claims] = lambda: {
        "sub": "user_original",
        "email": "cliente@example.com",
    }

    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=USUARIO))

    crear = Mock()
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    respuesta = cliente.get("/acceso/me")

    assert respuesta.status_code == 200
    assert respuesta.json()["clerk_user_id"] == "user_original"
    assert respuesta.json()["rol"] == "CLIENTE"

    crear.assert_not_called()


def test_api_sin_autenticacion(api):
    _, cliente = api

    respuesta = cliente.get("/acceso/me")

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "NoAutenticado"


def test_api_correo_ausente(api, monkeypatch):
    app, cliente = api

    app.dependency_overrides[required_claims] = lambda: {
        "sub": "user_nuevo",
    }

    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))

    respuesta = cliente.get("/acceso/me")

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "PeticionInvalida"
