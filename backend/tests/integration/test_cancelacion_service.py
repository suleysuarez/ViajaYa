"""Pruebas de integración de cancelaciones y reembolsos.

Autor: Brayan.
Tarea: A7c.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.services.venta import cancelacion_service

pytestmark = pytest.mark.integration


def cambiar_salida(db, id_viaje, horas):
    """Modifica la salida para simular distintas anticipaciones."""

    ahora = db.scalar(text("SELECT timezone('America/Bogota', clock_timestamp())"))

    salida = ahora + timedelta(hours=horas)

    db.execute(
        text("""
            UPDATE viaje
            SET fecha_salida = :fecha,
                hora_salida = :hora,
                fecha_llegada_estimada = :llegada
            WHERE id_viaje = :id
        """),
        {
            "fecha": salida.date(),
            "hora": salida.time(),
            "llegada": salida + timedelta(hours=3),
            "id": id_viaje,
        },
    )


@pytest.mark.parametrize(
    "horas,tasa,monto",
    [
        (48, 90, Decimal("45000.00")),
        (12, 50, Decimal("25000.00")),
        (1, 0, Decimal("0.00")),
    ],
)
def test_consultar_reembolso(db, compra_pagada, horas, tasa, monto):
    compra = compra_pagada

    cambiar_salida(db, compra["id_viaje"], horas)

    resultado = cancelacion_service.reembolso(
        db,
        compra["id_tiquete"],
        compra["id_usuario"],
        confirmar=False,
    )

    assert resultado["porcentaje_reembolso"] == tasa
    assert resultado["monto_reembolso"] == monto

    cantidad = db.scalar(
        text("""
            SELECT COUNT(*) FROM cancelacion
            WHERE id_tiquete = :id
        """),
        {"id": compra["id_tiquete"]},
    )

    estado = db.scalar(
        text("""
            SELECT estado FROM tiquete
            WHERE id_tiquete = :id
        """),
        {"id": compra["id_tiquete"]},
    )

    assert cantidad == 0
    assert estado == "ACTIVO"


def test_rechazar_viaje_que_ya_salio(db, compra_pagada):
    compra = compra_pagada

    cambiar_salida(db, compra["id_viaje"], -1)

    with pytest.raises(HTTPException) as error:
        cancelacion_service.reembolso(
            db,
            compra["id_tiquete"],
            compra["id_usuario"],
            confirmar=True,
        )

    assert error.value.status_code == 409


def test_rechazar_tiquete_pendiente(db, compra_pendiente):
    compra = compra_pendiente

    with pytest.raises(HTTPException) as error:
        cancelacion_service.reembolso(
            db,
            compra["id_tiquete"],
            compra["id_usuario"],
            confirmar=True,
        )

    assert error.value.status_code == 409


def test_confirmar_cancelacion(db, compra_pagada):
    compra = compra_pagada

    resultado = cancelacion_service.reembolso(
        db,
        compra["id_tiquete"],
        compra["id_usuario"],
        confirmar=True,
    )

    assert resultado["porcentaje_reembolso"] == 90
    assert resultado["monto_reembolso"] == Decimal("45000.00")

    registro = (
        db.execute(
            text("""
            SELECT porcentaje_reembolso, monto_reembolso
            FROM cancelacion
            WHERE id_tiquete = :id
        """),
            {"id": compra["id_tiquete"]},
        )
        .mappings()
        .one()
    )

    assert registro["porcentaje_reembolso"] == 90
    assert registro["monto_reembolso"] == Decimal("45000.00")

    estado = db.scalar(
        text("""
            SELECT estado FROM tiquete
            WHERE id_tiquete = :id
        """),
        {"id": compra["id_tiquete"]},
    )

    assert estado == "CANCELADO"

    reembolsado = db.scalar(
        text("""
            SELECT reembolsado FROM pago
            WHERE id_pago = :id
        """),
        {"id": compra["id_pago"]},
    )

    assert reembolsado == Decimal("45000.00")

    puntos_compra = db.scalar(
        text("""
            SELECT puntos_ganados FROM compra
            WHERE id_compra = :id
        """),
        {"id": compra["id_compra"]},
    )

    puntos_usuario = db.scalar(
        text("""
            SELECT puntos_acumulados FROM usuario
            WHERE id_usuario = :id
        """),
        {"id": compra["id_usuario"]},
    )

    assert puntos_compra == 0
    assert puntos_usuario == 0
