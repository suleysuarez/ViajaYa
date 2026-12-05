from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.core import security
from app.core.config import settings
from app.main import app
from app.routers.programacion.viajes import conexion

client = TestClient(app)


@pytest.fixture
def db_user(monkeypatch):
    user = {
        "id_usuario": 1,
        "clerk_user_id": "user_test",
        "correo": "cliente@example.com",
        "nombre": "Usuario",
        "apellido": "Prueba",
        "rol": "CLIENTE",
    }

    db = MagicMock()
    db.execute.return_value.mappings.return_value.first.return_value = user

    monkeypatch.setitem(
        app.dependency_overrides,
        conexion,
        lambda: db,
    )

    return user


@pytest.fixture
def create_token(monkeypatch):
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    monkeypatch.setattr(
        settings,
        "clerk_issuer",
        "https://clerk.example.com",
    )

    monkeypatch.setattr(
        settings,
        "clerk_jwks_url",
        "https://clerk.example.com/jwks",
    )

    monkeypatch.setattr(
        settings,
        "clerk_authorized_parties",
        ["http://localhost:5173"],
    )

    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: SimpleNamespace(
            get_signing_key_from_jwt=lambda token: SimpleNamespace(key=private_key.public_key())
        ),
    )

    def generate(role="CLIENTE", **claims):
        now = int(datetime.now(timezone.utc).timestamp())

        payload = {
            "sub": "user_test",
            "sid": "session_test",
            "iss": settings.clerk_issuer,
            "azp": "http://localhost:5173",
            "iat": now,
            "nbf": now,
            "exp": now + 60,
            "email": "cliente@example.com",
            "viajaya_role": role,
        }

        payload.update(claims)

        return jwt.encode(
            payload,
            private_key,
            algorithm="RS256",
        )

    return generate


def headers(token):
    return {"Authorization": f"Bearer {token}"}



def test_without_token(db_user):
    response = client.get("/acceso/me")

    assert response.status_code == 401


def test_invalid_token(create_token, db_user):
    response = client.get(
        "/acceso/me",
        headers=headers("invalid-token"),
    )

    assert response.status_code == 401


def test_authenticated_client(create_token, db_user):
    response = client.get(
        "/acceso/me",
        headers=headers(create_token()),
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "CLIENTE"


def test_client_cannot_access_admin(create_token, db_user):
    response = client.get(
        "/acceso/admin/clientes",
        headers=headers(create_token()),
    )

    assert response.status_code == 403


def test_admin_access(create_token, db_user):
    db_user["rol"] = "ADMINISTRADOR"

    response = client.get(
        "/acceso/me",
        headers=headers(create_token()),
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "ADMINISTRADOR"


def test_expired_token(create_token, db_user):
    response = client.get(
        "/acceso/me",
        headers=headers(create_token(exp=1)),
    )

    assert response.status_code == 401


def test_unauthorized_origin(create_token, db_user):
    token = create_token(
        azp="https://unauthorized.example.com"
    )

    response = client.get(
        "/acceso/me",
        headers=headers(token),
    )

    assert response.status_code == 401


def test_clerk_role_cannot_grant_admin(create_token, db_user):
    token = create_token("ADMIN")

    response = client.get(
        "/acceso/admin/clientes",
        headers=headers(token),
    )

    assert response.status_code == 403


def test_inactive_session(create_token, db_user):
    token = create_token(sts="pending")

    response = client.get(
        "/acceso/me",
        headers=headers(token),
    )

    assert response.status_code == 401


def test_user_profile(create_token, db_user):
    response = client.get(
        "/acceso/me",
        headers=headers(create_token()),
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "CLIENTE"
    assert response.json()["clerk_user_id"] == "user_test"


@pytest.mark.parametrize(
    "path",
    [
        "/acceso/auth/me",
        "/acceso/auth/admin",
    ],
)
def test_legacy_auth_routes_removed(path):
    response = client.get(path)

    assert response.status_code == 404


def test_admin_without_token(db_user):
    response = client.get("/acceso/admin/clientes")

    assert response.status_code == 401


def test_clerk_role_does_not_change_local_role(
    create_token, db_user
):
    response = client.get(
        "/acceso/me",
        headers=headers(create_token("ADMINISTRADOR")),
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "CLIENTE"


def test_update_profile_without_token(db_user):
    response = client.patch(
        "/acceso/me",
        json={"telefono": "3001234567"},
    )

    assert response.status_code == 401



def test_admin_can_access_client_management(
    create_token, db_user, monkeypatch
):
    from app.services import gestion as gestion_service

    db_user["rol"] = "ADMINISTRADOR"

    consultar = MagicMock(
        return_value={
            "clientes": [],
            "total": 0,
            "page": 1,
            "size": 20,
            "total_paginas": 0,
        }
    )

    monkeypatch.setattr(
        gestion_service,
        "listar_clientes",
        consultar,
    )

    response = client.get(
        "/acceso/admin/clientes",
        headers=headers(create_token()),
    )

    assert response.status_code == 200
    assert response.json()["clientes"] == []
    assert response.json()["total"] == 0

    consultar.assert_called_once()


def test_authenticated_user_can_update_profile(
    create_token, db_user, monkeypatch
):
    from app.repositories.acceso import usuario as usuario_repo

    actualizar = MagicMock(
        return_value={
            **db_user,
            "telefono": "3001234567",
        }
    )

    monkeypatch.setattr(
        usuario_repo,
        "actualizar_perfil",
        actualizar,
    )

    response = client.patch(
        "/acceso/me",
        headers=headers(create_token()),
        json={"telefono": "3001234567"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["telefono"] == "3001234567"
    assert data["id_usuario"] == db_user["id_usuario"]
    assert data["clerk_user_id"] == "user_test"
    assert data["rol"] == "CLIENTE"

    actualizar.assert_called_once()

    args = actualizar.call_args.args

    assert args[1] == db_user["id_usuario"]
    assert args[2] == {"telefono": "3001234567"}