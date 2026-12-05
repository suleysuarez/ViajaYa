
"""Pruebas de verificacion del correo principal para B3."""

from unittest.mock import Mock

import httpx
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.services.acceso import clerk_identity


@pytest.fixture
def usuario_clerk():
    return {
        "id": "user_test",
        "primary_email_address_id": "email_principal",
        "email_addresses": [
            {
                "id": "email_principal",
                "email_address": "cliente@example.com",
                "verification": {"status": "verified"},
            },
            {
                "id": "email_secundario",
                "email_address": "secundario@example.com",
                "verification": {"status": "verified"},
            },
        ],
    }


@pytest.fixture(autouse=True)
def configurar_clerk(monkeypatch):
    monkeypatch.setattr(settings, "clerk_secret_key", "clave-de-prueba")

    # Impide consultas reales durante estas pruebas.
    monkeypatch.setattr(
        clerk_identity.httpx,
        "get",
        Mock(side_effect=AssertionError("Consulta no simulada")),
    )


def simular_respuesta(monkeypatch, datos, estado=200):
    respuesta = httpx.Response(
        estado,
        json=datos,
        request=httpx.Request(
            "GET", "https://api.clerk.com/v1/users/user_test"
        ),
    )

    consulta = Mock(return_value=respuesta)

    monkeypatch.setattr(clerk_identity.httpx, "get", consulta)

    return consulta


def test_correo_principal_verificado(monkeypatch, usuario_clerk):
    consulta = simular_respuesta(monkeypatch, usuario_clerk)

    clerk_identity.verificar_correo_principal(
        "user_test", "cliente@example.com"
    )

    consulta.assert_called_once()


def test_normalizar_correo(monkeypatch, usuario_clerk):
    simular_respuesta(monkeypatch, usuario_clerk)

    clerk_identity.verificar_correo_principal(
        "user_test", " CLIENTE@EXAMPLE.COM "
    )


def test_secundario_verificado_no_es_suficiente(
    monkeypatch, usuario_clerk
):
    usuario_clerk["email_addresses"][0]["verification"] = {
        "status": "unverified"
    }

    simular_respuesta(monkeypatch, usuario_clerk)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 403


def test_correo_no_coincide(monkeypatch, usuario_clerk):
    simular_respuesta(monkeypatch, usuario_clerk)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "secundario@example.com"
        )

    assert error.value.status_code == 403


def test_identidad_no_coincide(monkeypatch, usuario_clerk):
    usuario_clerk["id"] = "user_otro"

    simular_respuesta(monkeypatch, usuario_clerk)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 401


@pytest.mark.parametrize(
    "principal",
    [None, "", "email_inexistente"],
)
def test_correo_principal_ausente(
    monkeypatch, usuario_clerk, principal
):
    usuario_clerk["primary_email_address_id"] = principal

    simular_respuesta(monkeypatch, usuario_clerk)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 403


def test_usuario_inexistente(monkeypatch):
    simular_respuesta(monkeypatch, {}, estado=404)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 401


@pytest.mark.parametrize("estado", [401, 403, 429, 500, 503])
def test_error_api_clerk(monkeypatch, estado):
    simular_respuesta(monkeypatch, {}, estado=estado)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 503


def test_timeout_clerk(monkeypatch):
    monkeypatch.setattr(
        clerk_identity.httpx,
        "get",
        Mock(side_effect=httpx.ReadTimeout("Timeout simulado")),
    )

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 503


def test_clave_no_configurada(monkeypatch):
    monkeypatch.setattr(settings, "clerk_secret_key", "")

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 503


@pytest.mark.parametrize(
    "datos",
    [[], {"id": "user_test", "email_addresses": None}],
)
def test_respuesta_invalida(monkeypatch, datos):
    simular_respuesta(monkeypatch, datos)

    with pytest.raises(HTTPException) as error:
        clerk_identity.verificar_correo_principal(
            "user_test", "cliente@example.com"
        )

    assert error.value.status_code == 503