"""Pruebas de integración de pagos con PostgreSQL real.

Autor: Suley.
Tarea: A7a.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy import text

from app.core.config import settings
from app.services.venta import pago_service

pytestmark = pytest.mark.integration


def _quitar_pago_pendiente(db, id_compra: int) -> None:
    """Elimina el pago PENDIENTE sembrado por el fixture.

    El fixture usa una referencia aleatoria que la pasarela simulada
    rechazaría; el pago real debe crearse con una referencia ``SIM-``.
    """

    db.execute(text("DELETE FROM pago WHERE id_compra=:id"), {"id": id_compra})


def _puntos_usuario(db, id_usuario: int) -> int:
    return int(
        db.scalar(
            text("SELECT puntos_acumulados FROM usuario WHERE id_usuario=:u"),
            {"u": id_usuario},
        )
        or 0
    )


def test_pago_unico_aprueba_y_actualiza_compra_tiquete_reserva(db, compra_pendiente):
    compra = compra_pendiente
    _quitar_pago_pendiente(db, compra["id_compra"])

    resultado = pago_service.pagar(
        db,
        compra["id_compra"],
        compra["id_usuario"],
        "TARJETA",
    )

    assert resultado["estado"] == "APROBADO"
    assert resultado["simulado"] is True

    assert (
        db.scalar(
            text("SELECT estado FROM compra WHERE id_compra=:id"),
            {"id": compra["id_compra"]},
        )
        == "PAGADA"
    )
    assert (
        db.scalar(
            text("SELECT estado FROM tiquete WHERE id_tiquete=:id"),
            {"id": compra["id_tiquete"]},
        )
        == "ACTIVO"
    )
    assert (
        db.scalar(
            text("SELECT estado FROM reserva_silla WHERE id_reserva=:id"),
            {"id": compra["id_reserva"]},
        )
        == "CONFIRMADA"
    )

    esperados = 50000 // settings.puntos_por_pesos
    assert (
        db.scalar(
            text("SELECT puntos_ganados FROM compra WHERE id_compra=:id"),
            {"id": compra["id_compra"]},
        )
        == esperados
    )
    assert _puntos_usuario(db, compra["id_usuario"]) == esperados


def test_doble_pago_devuelve_409_y_no_duplica_pago_ni_puntos(db, compra_pendiente):
    compra = compra_pendiente
    _quitar_pago_pendiente(db, compra["id_compra"])

    pago_service.pagar(db, compra["id_compra"], compra["id_usuario"], "TARJETA")
    puntos_tras_primer_pago = _puntos_usuario(db, compra["id_usuario"])

    with pytest.raises(HTTPException) as exc:
        pago_service.pagar(db, compra["id_compra"], compra["id_usuario"], "TARJETA")

    assert exc.value.status_code == 409

    aprobados = db.scalar(
        text(
            "SELECT count(*) FROM pago "
            "WHERE id_compra=:id AND estado='APROBADO'"
        ),
        {"id": compra["id_compra"]},
    )
    assert aprobados == 1
    assert _puntos_usuario(db, compra["id_usuario"]) == puntos_tras_primer_pago


def test_reintento_con_misma_clave_idempotente_devuelve_el_mismo_pago(db, compra_pendiente):
    compra = compra_pendiente
    _quitar_pago_pendiente(db, compra["id_compra"])
    clave = "a7a-pago-unico"

    primero = pago_service.pagar(
        db,
        compra["id_compra"],
        compra["id_usuario"],
        "TARJETA",
        idempotency_key=clave,
    )
    segundo = pago_service.pagar(
        db,
        compra["id_compra"],
        compra["id_usuario"],
        "TARJETA",
        idempotency_key=clave,
    )

    assert segundo["id_pago"] == primero["id_pago"]

    total = db.scalar(
        text("SELECT count(*) FROM pago WHERE id_compra=:id"),
        {"id": compra["id_compra"]},
    )
    assert total == 1



def test_pago_pse_guarda_el_banco_para_el_comprobante(db, compra_pendiente):
    compra = compra_pendiente
    _quitar_pago_pendiente(db, compra["id_compra"])

    resultado = pago_service.pagar(
        db,
        compra["id_compra"],
        compra["id_usuario"],
        "PSE",
        entidad="BANCOLOMBIA",
    )

    assert resultado["estado"] == "APROBADO"
    assert resultado["entidad"] == "BANCOLOMBIA"
    assert db.scalar(
        text("SELECT entidad FROM pago WHERE id_pago=:id"),
        {"id": resultado["id_pago"]},
    ) == "BANCOLOMBIA"
