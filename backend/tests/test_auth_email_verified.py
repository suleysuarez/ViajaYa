
"""Pruebas de registro con correo verificado para B3."""

from unittest.mock import MagicMock, Mock

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.repositories.acceso import usuario as repo
from app.services.acceso import auth_service

USUARIO = {
    "id_usuario": 1,
    "clerk_user_id": "user_test",
    "correo": "cliente@example.com",
    "nombre": "Cliente",
    "apellido": "Prueba",
    "rol": "CLIENTE",
}


@pytest.fixture
def contexto(monkeypatch):
    db = MagicMock()

    obtener = Mock(side_effect=[None, USUARIO])
    buscar_correo = Mock(return_value=None)
    crear = Mock()
    verificar = Mock()

    monkeypatch.setattr(repo, "obtener_por_clerk", obtener)
    monkeypatch.setattr(repo, "obtener_por_correo", buscar_correo)
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    monkeypatch.setattr(
        auth_service, "verificar_correo_principal", verificar
    )

    monkeypatch.setattr(
        settings, "clerk_require_email_verified", True
    )

    return db, crear, verificar, obtener


def test_registro_verificado(contexto):
    db, crear, verificar, _ = contexto

    resultado = auth_service.obtener_o_crear_usuario(
        db,
        {
            "sub": "user_test",
            "email": " CLIENTE@EXAMPLE.COM ",
            "email_verified": True,
        },
    )

    verificar.assert_called_once_with(
        "user_test", "cliente@example.com"
    )

    crear.assert_called_once()
    assert resultado == USUARIO


@pytest.mark.parametrize(
    "valor",
    [False, None, "true", "false", 1, 0],
)
def test_rechazar_verificacion_invalida(contexto, valor):
    db, crear, verificar, _ = contexto

    with pytest.raises(HTTPException) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_test",
                "email": "cliente@example.com",
                "email_verified": valor,
            },
        )

    assert error.value.status_code == 403
    crear.assert_not_called()
    verificar.assert_not_called()


def test_claim_ausente(contexto):
    db, crear, verificar, _ = contexto

    with pytest.raises(HTTPException) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_test",
                "email": "cliente@example.com",
            },
        )

    assert error.value.status_code == 403
    crear.assert_not_called()
    verificar.assert_not_called()


@pytest.mark.parametrize("estado", [401, 403, 503])
def test_error_verificacion_principal(contexto, estado):
    db, crear, verificar, _ = contexto

    verificar.side_effect = HTTPException(
        estado, "Verificacion rechazada"
    )

    with pytest.raises(HTTPException) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_test",
                "email": "cliente@example.com",
                "email_verified": True,
            },
        )

    assert error.value.status_code == estado
    crear.assert_not_called()


def test_usuario_existente_no_consulta_clerk(contexto):
    db, crear, verificar, obtener = contexto

    obtener.side_effect = None
    obtener.return_value = USUARIO

    resultado = auth_service.obtener_o_crear_usuario(
        db, {"sub": "user_test"}
    )

    assert resultado == USUARIO
    verificar.assert_not_called()
    crear.assert_not_called()


def test_modo_compatible(contexto, monkeypatch):
    db, crear, verificar, _ = contexto

    monkeypatch.setattr(
        settings, "clerk_require_email_verified", False
    )

    resultado = auth_service.obtener_o_crear_usuario(
        db,
        {
            "sub": "user_test",
            "email": "cliente@example.com",
        },
    )

    assert resultado == USUARIO
    crear.assert_called_once()
    verificar.assert_not_called()


def test_modo_compatible_rechaza_false(contexto, monkeypatch):
    db, crear, verificar, _ = contexto

    monkeypatch.setattr(
        settings, "clerk_require_email_verified", False
    )

    with pytest.raises(HTTPException) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_test",
                "email": "cliente@example.com",
                "email_verified": False,
            },
        )

    assert error.value.status_code == 403
    crear.assert_not_called()
    verificar.assert_not_called()
