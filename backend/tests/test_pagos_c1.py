"""Regresiones de C1: compra pagada, doble pago y abandono coherente."""

from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from app.repositories.venta import operaciones as ops
from app.services.venta import compra_service


def test_pago_aprobado_deja_compra_pagada_despues_de_activar_tiquetes() -> None:
    db = Mock()
    gestor = Mock()
    with (
        patch.object(
            ops,
            "compra",
            return_value={"estado": "PENDIENTE", "total": Decimal("38000")},
        ),
        patch.object(ops, "compra_vencida", return_value=False),
        patch.object(ops, "filas", return_value=[]),
        patch.object(ops, "crear_pago", return_value=7),
        patch.object(ops, "asignar_puntos", gestor.asignar_puntos),
        patch.object(ops, "sumar_puntos_usuario", gestor.sumar_puntos_usuario),
        patch.object(ops, "activar_tiquetes", gestor.activar_tiquetes),
        patch.object(ops, "confirmar_reservas", gestor.confirmar_reservas),
        patch.object(ops, "cambiar_estado", gestor.cambiar_estado),
        patch.object(ops, "primero", return_value={"id_pago": 7, "estado": "APROBADO"}),
    ):
        resultado = ops.pagar(db, 1, 2, "PSE", "APROBADO")

    assert resultado["estado"] == "APROBADO"
    assert [llamada[0] for llamada in gestor.mock_calls] == [
        "asignar_puntos",
        "sumar_puntos_usuario",
        "activar_tiquetes",
        "confirmar_reservas",
        "cambiar_estado",
    ]
    gestor.asignar_puntos.assert_called_once_with(db, 1, 38)
    gestor.sumar_puntos_usuario.assert_called_once_with(db, 2, 38)
    gestor.cambiar_estado.assert_called_once_with(db, 1, "PAGADA")


def test_segundo_pago_aprobado_responde_409_sin_escribir() -> None:
    db = Mock()
    with (
        patch.object(
            ops,
            "compra",
            return_value={"estado": "PAGADA", "total": Decimal("38000")},
        ),
        patch.object(ops, "compra_vencida", return_value=False),
        patch.object(ops, "crear_pago") as crear_pago,
        patch.object(ops, "asignar_puntos") as asignar_puntos,
        patch.object(ops, "cambiar_estado") as cambiar_estado,
    ):
        with pytest.raises(HTTPException) as exc:
            ops.pagar(db, 1, 2, "PSE", "APROBADO")

    assert exc.value.status_code == 409
    assert "pagada" in str(exc.value.detail).lower()
    crear_pago.assert_not_called()
    asignar_puntos.assert_not_called()
    cambiar_estado.assert_not_called()
    db.execute.assert_not_called()


def test_pago_rechazado_no_marca_la_compra_pagada() -> None:
    db = Mock()
    with (
        patch.object(
            ops,
            "compra",
            return_value={"estado": "PENDIENTE", "total": Decimal("38000")},
        ),
        patch.object(ops, "compra_vencida", return_value=False),
        patch.object(ops, "filas", return_value=[]),
        patch.object(ops, "crear_pago", return_value=9),
        patch.object(ops, "cambiar_estado") as cambiar_estado,
        patch.object(ops, "primero", return_value={"id_pago": 9, "estado": "RECHAZADO"}),
    ):
        resultado = ops.pagar(db, 1, 2, "PSE", "RECHAZADO")

    assert resultado["estado"] == "RECHAZADO"
    cambiar_estado.assert_not_called()


def test_abandonar_compra_pagada_responde_409() -> None:
    with (
        patch.object(ops, "compra", return_value={"estado": "PAGADA"}),
        patch.object(ops, "liberar") as liberar,
    ):
        with pytest.raises(HTTPException) as exc:
            compra_service.abandonar(Mock(), 1, 2)

    assert exc.value.status_code == 409
    liberar.assert_not_called()


def test_abandonar_pendiente_anula_tiquetes_y_libera_sillas() -> None:
    db = Mock()
    with (
        patch.object(ops, "compra", return_value={"estado": "PENDIENTE"}),
        patch.object(ops, "pago_aprobado", return_value=False),
        patch.object(ops, "liberar") as liberar,
        patch.object(ops, "detalle", return_value={"estado": "RECHAZADA"}),
    ):
        resultado = compra_service.abandonar(db, 1, 2)

    assert resultado == {"estado": "RECHAZADA"}
    liberar.assert_called_once_with(db, 1, "RECHAZADA")


def test_abandonar_con_pago_aprobado_responde_409() -> None:
    with (
        patch.object(ops, "compra", return_value={"estado": "PENDIENTE"}),
        patch.object(ops, "pago_aprobado", return_value=True),
        patch.object(ops, "liberar") as liberar,
    ):
        with pytest.raises(HTTPException) as exc:
            compra_service.abandonar(Mock(), 1, 2)

    assert exc.value.status_code == 409
    liberar.assert_not_called()
