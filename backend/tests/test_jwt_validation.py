
"""Pruebas de validacion JWT y audiencia para B3."""

from datetime import datetime, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from app.core import security
from app.core.config import settings


@pytest.fixture
def generar_token(monkeypatch):
    clave = rsa.generate_private_key(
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
        settings, "clerk_authorized_parties", ["http://localhost:5173"]
    )
    monkeypatch.setattr(settings, "clerk_audience", "viajaya-api")

    monkeypatch.setattr(
        security,
        "get_jwks_client",
        lambda: SimpleNamespace(
            get_signing_key_from_jwt=lambda token: SimpleNamespace(
                key=clave.public_key()
            )
        ),
    )

    def generar(omitir=(), otra_clave=False, **claims):
        ahora = int(datetime.now(timezone.utc).timestamp())

        payload = {
            "sub": "user_test",
            "sid": "session_test",
            "iss": settings.clerk_issuer,
            "azp": "http://localhost:5173",
            "iat": ahora,
            "nbf": ahora,
            "exp": ahora + 60,
            "aud": "viajaya-api",
            "email": "cliente@example.com",
            "email_verified": True,
        }

        payload.update(claims)

        for campo in omitir:
            payload.pop(campo, None)

        firma = clave

        if otra_clave:
            firma = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048,
            )

        return jwt.encode(payload, firma, algorithm="RS256")

    return generar


def test_audiencia_correcta(generar_token):
    payload = security.verify_token(generar_token())
    assert payload["aud"] == "viajaya-api"


@pytest.mark.parametrize(
    "audiencia",
    ["otra-api", "", None, 123, ["otra-api"]],
)
def test_audiencia_invalida(generar_token, audiencia):
    with pytest.raises(HTTPException) as error:
        security.verify_token(generar_token(aud=audiencia))

    assert error.value.status_code == 401


def test_audiencia_ausente(generar_token):
    with pytest.raises(HTTPException) as error:
        security.verify_token(generar_token(omitir=("aud",)))

    assert error.value.status_code == 401


def test_audiencia_en_lista(generar_token):
    payload = security.verify_token(
        generar_token(aud=["viajaya-api", "otra-api"])
    )

    assert "viajaya-api" in payload["aud"]


def test_compatibilidad_sin_audiencia(generar_token, monkeypatch):
    monkeypatch.setattr(settings, "clerk_audience", "")

    payload = security.verify_token(
        generar_token(omitir=("aud",))
    )

    assert payload["sub"] == "user_test"


def test_audiencia_no_configurada(generar_token, monkeypatch):
    monkeypatch.setattr(settings, "clerk_audience", "")

    with pytest.raises(HTTPException) as error:
        security.verify_token(generar_token())

    assert error.value.status_code == 401


def test_firma_invalida(generar_token):
    with pytest.raises(HTTPException) as error:
        security.verify_token(generar_token(otra_clave=True))

    assert error.value.status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"exp": 1},
        {"iss": "https://otro-emisor.example.com"},
        {"azp": "https://origen-no-autorizado.example.com"},
        {"sts": "pending"},
    ],
)
def test_conservar_validaciones_anteriores(generar_token, claims):
    with pytest.raises(HTTPException) as error:
        security.verify_token(generar_token(**claims))

    assert error.value.status_code == 401
