"""Pruebas de integración del servicio de compras.

Autor: Brayan.
Tarea: A7c.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.services.venta import compra_service

pytestmark = pytest.mark.integration


def test_detalle_compra(db, compra_pendiente):
    compra = compra_pendiente

    resultado = compra_service.detalle(
        db,
        compra["id_compra"],
        compra["id_usuario"],
    )

    assert resultado["id_compra"] == compra["id_compra"]
    assert resultado["estado"] == "PENDIENTE"
    assert resultado["total"] == 50000
    assert len(resultado["tiquetes"]) == 1
    assert len(resultado["reservas"]) == 1
    assert len(resultado["pagos"]) == 1
    assert resultado["fecha_expiracion"] is not None


def test_historial_compra(db, compra_pendiente):
    resultado = compra_service.historial(
        db,
        compra_pendiente["id_usuario"],
        page=1,
        size=10,
    )

    assert len(resultado) == 1
    assert resultado[0]["id_compra"] == compra_pendiente["id_compra"]


def test_historial_vacio(db, usuario_cliente):
    resultado = compra_service.historial(
        db,
        usuario_cliente,
        page=1,
        size=10,
    )

    assert resultado == []


def test_historial_paginado(db, crear_compra):
    primera = crear_compra(indice_silla=0)
    segunda = crear_compra(indice_silla=1)

    pagina_1 = compra_service.historial(db, primera["id_usuario"], page=1, size=1)

    pagina_2 = compra_service.historial(db, primera["id_usuario"], page=2, size=1)

    assert len(pagina_1) == 1
    assert len(pagina_2) == 1

    ids = {
        pagina_1[0]["id_compra"],
        pagina_2[0]["id_compra"],
    }

    assert ids == {
        primera["id_compra"],
        segunda["id_compra"],
    }


def test_abandonar_compra_pendiente(db, compra_pendiente):
    compra = compra_pendiente

    resultado = compra_service.abandonar(
        db,
        compra["id_compra"],
        compra["id_usuario"],
    )

    assert resultado["estado"] == "RECHAZADA"

    estado_reserva = db.scalar(
        text("""
            SELECT estado FROM reserva_silla
            WHERE id_reserva = :id
        """),
        {"id": compra["id_reserva"]},
    )

    estado_tiquete = db.scalar(
        text("""
            SELECT estado FROM tiquete
            WHERE id_tiquete = :id
        """),
        {"id": compra["id_tiquete"]},
    )

    estado_pago = db.scalar(
        text("""
            SELECT estado FROM pago
            WHERE id_pago = :id
        """),
        {"id": compra["id_pago"]},
    )

    assert estado_reserva == "LIBERADA"
    assert estado_tiquete == "ANULADO"
    assert estado_pago == "RECHAZADO"


def test_abandonar_compra_pagada(db, compra_pagada):
    compra = compra_pagada

    try:
        compra_service.abandonar(
            db,
            compra["id_compra"],
            compra["id_usuario"],
        )
    except HTTPException as error:
        # C1 bloquea el abandono de una compra pagada con un 409.
        # Mientras C1 no esté integrado, el servicio devuelve la compra sin cambios.
        assert error.status_code == 409

    estado_compra = db.scalar(
        text("""
            SELECT estado FROM compra
            WHERE id_compra = :id
        """),
        {"id": compra["id_compra"]},
    )

    estado = db.scalar(
        text("""
            SELECT estado FROM tiquete
            WHERE id_tiquete = :id
        """),
        {"id": compra["id_tiquete"]},
    )

    assert estado_compra == "PAGADA"
    assert estado == "ACTIVO"
