from datetime import datetime, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from app.core import security
from app.core.config import settings
from app.main import app

client = TestClient(app)


@pytest.fixture
def create_token(monkeypatch):
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    monkeypatch.setattr(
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
        now = int(datetime.now(timezone.utc).timestamp())

        payload = {
            "sub": "user_test",
            "sid": "session_test",
            "iss": settings.clerk_issuer,
            "azp": "http://localhost:5173",
            "iat": now,
            "nbf": now,
            "exp": now + 60,
            "viajaya_role": role,
        }

        payload.update(claims)

        return jwt.encode(
            payload,
            private_key,
            algorithm="RS256",
        )

    return generate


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


def test_client_cannot_access_admin(create_token):
    token = create_token()

    response = client.get(
        "/acceso/auth/admin",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403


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


def test_unauthorized_origin(create_token):
    token = create_token(azp="https://unauthorized.example.com")

    response = client.get(
        "/acceso/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
