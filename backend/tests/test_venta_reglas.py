"""Pruebas de los límites temporales del reembolso y el rol administrativo."""

import pytest
from fastapi import HTTPException

from app.core.clerk import administrador
from app.repositories.venta.operaciones import porcentaje


@pytest.mark.parametrize(("s", "esperado"), [(86401, 90), (86400, 50), (7200, 50), (7199, 0)])
def test_bordes(s: int, esperado: int) -> None:
    assert porcentaje(s) == esperado


def test_salida_impide_cancelar() -> None:
    with pytest.raises(HTTPException) as error:
        porcentaje(0)
    assert error.value.status_code == 409


def test_cliente_no_administra() -> None:
    with pytest.raises(HTTPException) as error:
        administrador({"rol": "CLIENTE"})
    assert error.value.status_code == 403
