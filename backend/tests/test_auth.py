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

        settings, "clerk_issuer", "https://clerk.example.com"
    )
    monkeypatch.setattr(
        settings, "clerk_jwks_url", "https://clerk.example.com/jwks"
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
            get_signing_key_from_jwt=lambda token: SimpleNamespace(
                key=private_key.public_key()
            )
        ),
    )

    def generate(role="CLIENTE", **claims):
        now = int(
            datetime.now(timezone.utc).timestamp()
        )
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
    return {
        "Authorization": f"Bearer {token}"
    }


def test_without_token(db_user):
    response = client.get("/acceso/auth/me")

    assert response.status_code == 401


def test_invalid_token(create_token, db_user):
    response = client.get(
        "/acceso/auth/me",
        headers=headers("invalid-token"),
    )

    assert response.status_code == 401


def test_authenticated_client(create_token, db_user):
    response = client.get(
        "/acceso/auth/me",
        headers=headers(create_token()),
def test_without_token():
    response = client.get("/acceso/auth/me")
    assert response.status_code == 401


def test_invalid_token(create_token):
    response = client.get(
        "/acceso/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401


def test_authenticated_client(create_token):
    token = create_token()

    response = client.get(
        "/acceso/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["rol"] == "CLIENTE"


def test_client_cannot_access_admin(
    create_token, db_user
):
    response = client.get(
        "/acceso/auth/admin",
        headers=headers(create_token()),
def test_client_cannot_access_admin(create_token):
    token = create_token()

    response = client.get(
        "/acceso/auth/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


def test_admin_access(create_token, db_user):
    db_user["rol"] = "ADMINISTRADOR"

    response = client.get(
        "/acceso/auth/admin",
        headers=headers(create_token()),
    )

    assert response.status_code == 200
    assert (
        response.json()["usuario"]["rol"]
        == "ADMINISTRADOR"
    )


def test_expired_token(create_token, db_user):
    response = client.get(
        "/acceso/auth/me",
        headers=headers(create_token(exp=1)),
    )

    assert response.status_code == 401


def test_unauthorized_origin(
    create_token, db_user
):
    token = create_token(
        azp="https://unauthorized.example.com"
    )

    response = client.get(
        "/acceso/auth/me",
        headers=headers(token),
def test_admin_access(create_token):
    token = create_token("ADMIN")

    response = client.get(
        "/acceso/auth/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["usuario"]["rol"] == "ADMIN"


def test_expired_token(create_token):
    token = create_token(exp=1)

    response = client.get(
        "/acceso/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_clerk_role_cannot_grant_admin(
    create_token, db_user
):
    token = create_token("ADMIN")

    response = client.get(
        "/acceso/auth/admin",
        headers=headers(token),
    )

    assert response.status_code == 403


def test_inactive_session(create_token, db_user):
    token = create_token(sts="pending")

    response = client.get(
        "/acceso/auth/me",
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
def test_unauthorized_origin(create_token):
    token = create_token(azp="https://unauthorized.example.com")

    response = client.get(
        "/acceso/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
