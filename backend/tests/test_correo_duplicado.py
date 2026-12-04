"""Pruebas de autenticación y correo único para A3b/M4."""

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import CorreoDuplicadoError
from app.repositories.acceso import usuario as repo
from app.services.acceso import auth_service

USUARIO = {
    "id_usuario": 1,
    "clerk_user_id": "user_original",
    "correo": "cliente@example.com",
    "nombre": "Cliente",
    "apellido": "Prueba",
    "rol": "CLIENTE",
}


@pytest.fixture
def db():
    return MagicMock()


def test_usuario_existente(db, monkeypatch):
    obtener = Mock(return_value=USUARIO)
    crear = Mock()

    monkeypatch.setattr(repo, "obtener_por_clerk", obtener)
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    resultado = auth_service.obtener_o_crear_usuario(
        db,
        {"sub": "user_original"},
    )

    assert resultado == USUARIO
    crear.assert_not_called()


@pytest.mark.parametrize(
    "correo",
    [
        "cliente@example.com",
        "CLIENTE@EXAMPLE.COM",
        "Cliente@Example.com",
        " cliente@example.com ",
    ],
)
def test_correo_de_otra_identidad(db, monkeypatch, correo):
    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))

    buscar = Mock(return_value=USUARIO)
    crear = Mock()

    monkeypatch.setattr(repo, "obtener_por_correo", buscar)
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    with pytest.raises(CorreoDuplicadoError) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {"sub": "user_otro", "email": correo},
        )

    assert error.value.status_code == 409
    buscar.assert_called_once_with(db, "cliente@example.com")
    crear.assert_not_called()


def test_crear_usuario_nuevo(db, monkeypatch):
    monkeypatch.setattr(
        repo,
        "obtener_por_clerk",
        Mock(side_effect=[None, USUARIO]),
    )
    monkeypatch.setattr(repo, "obtener_por_correo", Mock(return_value=None))

    crear = Mock()
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    resultado = auth_service.obtener_o_crear_usuario(
        db,
        {
            "sub": "user_original",
            "email": " CLIENTE@EXAMPLE.COM ",
            "given_name": "Cliente",
            "family_name": "Prueba",
        },
    )

    crear.assert_called_once_with(
        db,
        "user_original",
        "cliente@example.com",
        "Cliente",
        "Prueba",
    )

    assert resultado == USUARIO


@pytest.mark.parametrize(
    "correo",
    [None, "", "   ", 123],
)
def test_correo_invalido(db, monkeypatch, correo):
    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))

    crear = Mock()
    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    with pytest.raises(HTTPException) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {"sub": "user_nuevo", "email": correo},
        )

    assert error.value.status_code == 422
    crear.assert_not_called()


@pytest.mark.parametrize(
    "restriccion",
    [
        "usuario_correo_key",
        "uq_usuario_correo_normalizado",
    ],
)
def test_conflicto_durante_insercion(db, monkeypatch, restriccion):
    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))
    monkeypatch.setattr(repo, "obtener_por_correo", Mock(return_value=None))

    original = Exception("Correo duplicado")
    original.diag = SimpleNamespace(constraint_name=restriccion)

    crear = Mock(side_effect=IntegrityError("", {}, original))

    monkeypatch.setattr(repo, "crear_desde_clerk", crear)

    with pytest.raises(CorreoDuplicadoError) as error:
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_otro",
                "email": "cliente@example.com",
            },
        )

    assert error.value.status_code == 409


def test_otro_error_integridad_no_se_oculta(db, monkeypatch):
    monkeypatch.setattr(repo, "obtener_por_clerk", Mock(return_value=None))
    monkeypatch.setattr(repo, "obtener_por_correo", Mock(return_value=None))

    original = Exception("Otro conflicto")
    original.diag = SimpleNamespace(constraint_name="otra_restriccion")

    monkeypatch.setattr(
        repo,
        "crear_desde_clerk",
        Mock(side_effect=IntegrityError("", {}, original)),
    )

    with pytest.raises(IntegrityError):
        auth_service.obtener_o_crear_usuario(
            db,
            {
                "sub": "user_nuevo",
                "email": "nuevo@example.com",
            },
        )
