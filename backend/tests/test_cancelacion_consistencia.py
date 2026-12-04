"""Pruebas de consistencia entre cancelación de tiquetes y reserva de sillas."""

from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text

from app.integraciones.pasarela_pagos import Reembolso
from app.repositories.venta import operaciones as ops
from app.repositories.venta import reserva_silla as reserva_repo
from app.services.venta import cancelacion_service


def test_cancelar_tiquete_libera_reserva_en_misma_transaccion() -> None:
    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 1, 10, 0)
    tiquete = {
        "id_tiquete": 10,
        "id_compra": 20,
        "id_viaje": 30,
        "id_silla": 40,
        "valor": Decimal("50000"),
        "estado": "ACTIVO",
        "salida": datetime(2027, 1, 3, 10, 0),
    }

    with (
        patch.object(ops, "primero", return_value=tiquete),
        patch.object(
            ops,
            "pago_aprobado_compra",
            return_value={
                "reembolsado": Decimal("0"),
                "monto": Decimal("50000"),
                "referencia_pasarela": "SIM-PAGO-X",
            },
        ),
        patch.object(ops, "registrar_cancelacion") as registrar,
        patch.object(ops, "cambiar_estado_tiquete") as cambiar_tiquete,
        patch.object(ops, "liberar_reserva_confirmada") as liberar_reserva,
        patch.object(ops, "sumar_reembolso") as sumar_reembolso,
        patch.object(ops, "suma_activa", return_value=Decimal("0")),
        patch.object(ops, "compra", return_value={"puntos_ganados": 50}),
        patch.object(ops, "asignar_puntos"),
        patch.object(ops, "restar_puntos_usuario"),
    ):
        resultado = cancelacion_service.reembolso(db, 10, 7, confirmar=True)

    assert resultado == {"monto_reembolso": Decimal("45000.00"), "porcentaje_reembolso": 90}
    registrar.assert_called_once()
    cambiar_tiquete.assert_called_once_with(db, 10, "CANCELADO")
    liberar_reserva.assert_called_once_with(db, 20, 30, 40)
    sumar_reembolso.assert_called_once_with(db, 20, Decimal("45000.00"))


def test_reembolso_rechazado_por_la_pasarela_no_cancela_el_tiquete() -> None:
    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 1, 10, 0)
    tiquete = {
        "id_tiquete": 10,
        "id_compra": 20,
        "id_viaje": 30,
        "id_silla": 40,
        "valor": Decimal("50000"),
        "estado": "ACTIVO",
        "salida": datetime(2027, 1, 3, 10, 0),
    }

    class PasarelaRechaza:
        def reembolsar(self, **kwargs) -> Reembolso:
            return Reembolso("RECHAZADO", "SIM-REEMBOLSO-X")

    with (
        patch.object(ops, "primero", return_value=tiquete),
        patch.object(
            ops,
            "pago_aprobado_compra",
            return_value={
                "reembolsado": Decimal("0"),
                "monto": Decimal("50000"),
                "referencia_pasarela": "SIM-PAGO-X",
            },
        ),
        patch.object(cancelacion_service, "obtener_pasarela", return_value=PasarelaRechaza()),
        patch.object(ops, "registrar_cancelacion") as registrar,
        patch.object(ops, "cambiar_estado_tiquete") as cambiar_tiquete,
        patch.object(ops, "sumar_reembolso") as sumar_reembolso,
    ):
        with pytest.raises(HTTPException) as exc:
            cancelacion_service.reembolso(db, 10, 7, confirmar=True)

    assert exc.value.status_code == 402
    registrar.assert_not_called()
    cambiar_tiquete.assert_not_called()
    sumar_reembolso.assert_not_called()


def test_reembolso_que_supera_lo_pagado_responde_409_sin_llamar_pasarela() -> None:
    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 1, 10, 0)
    tiquete = {
        "id_tiquete": 10,
        "id_compra": 20,
        "id_viaje": 30,
        "id_silla": 40,
        "valor": Decimal("50000"),
        "estado": "ACTIVO",
        "salida": datetime(2027, 1, 3, 10, 0),
    }

    with (
        patch.object(ops, "primero", return_value=tiquete),
        patch.object(
            ops,
            "pago_aprobado_compra",
            return_value={
                "reembolsado": Decimal("40000"),
                "monto": Decimal("50000"),
                "referencia_pasarela": "SIM-PAGO-X",
            },
        ),
        patch.object(cancelacion_service, "obtener_pasarela") as obtener,
        patch.object(ops, "registrar_cancelacion") as registrar,
        patch.object(ops, "sumar_reembolso") as sumar_reembolso,
    ):
        with pytest.raises(HTTPException) as exc:
            cancelacion_service.reembolso(db, 10, 7, confirmar=True)

    assert exc.value.status_code == 409
    obtener.assert_not_called()
    registrar.assert_not_called()
    sumar_reembolso.assert_not_called()


def test_estimar_reembolso_no_modifica_tiquete_ni_reserva() -> None:
    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 1, 10, 0)
    tiquete = {
        "id_tiquete": 10,
        "id_compra": 20,
        "id_viaje": 30,
        "id_silla": 40,
        "valor": Decimal("50000"),
        "estado": "ACTIVO",
        "salida": datetime(2027, 1, 3, 10, 0),
    }

    with (
        patch.object(ops, "primero", return_value=tiquete),
        patch.object(ops, "registrar_cancelacion") as registrar,
        patch.object(ops, "cambiar_estado_tiquete") as cambiar_tiquete,
        patch.object(ops, "liberar_reserva_confirmada") as liberar_reserva,
    ):
        resultado = cancelacion_service.reembolso(db, 10, 7, confirmar=False)

    assert resultado == {"monto_reembolso": Decimal("45000.00"), "porcentaje_reembolso": 90}
    registrar.assert_not_called()
    cambiar_tiquete.assert_not_called()
    liberar_reserva.assert_not_called()


def test_verificar_consistencia_reservas_delega_al_repositorio() -> None:
    db = Mock()
    esperado = [{"id_tiquete": 10, "id_reserva": 55, "estado_reserva": "CONFIRMADA"}]
    with patch.object(ops, "inconsistencias_reserva_cancelacion", return_value=esperado) as spy:
        actual = cancelacion_service.verificar_consistencia_reservas(db)

    assert actual == esperado
    spy.assert_called_once_with(db)


def test_transicion_reserva_y_consulta_consistencia_sql() -> None:
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as db:
        db.execute(
            text(
                """CREATE TABLE tiquete (
                    id_tiquete INTEGER PRIMARY KEY,
                    id_compra INTEGER NOT NULL,
                    id_viaje INTEGER NOT NULL,
                    id_silla INTEGER NOT NULL,
                    estado TEXT NOT NULL
                )"""
            )
        )
        db.execute(
            text(
                """CREATE TABLE reserva_silla (
                    id_reserva INTEGER PRIMARY KEY,
                    id_compra INTEGER NOT NULL,
                    id_viaje INTEGER NOT NULL,
                    id_silla INTEGER NOT NULL,
                    estado TEXT NOT NULL
                )"""
            )
        )
        db.execute(
            text(
                """INSERT INTO tiquete (id_tiquete, id_compra, id_viaje, id_silla, estado) VALUES
                (1, 100, 10, 5, 'ACTIVO'),
                (2, 100, 10, 6, 'ACTIVO'),
                (3, 999, 10, 5, 'CANCELADO')"""
            )
        )
        db.execute(
            text(
                """INSERT INTO reserva_silla (id_reserva, id_compra, id_viaje, id_silla, estado)
                VALUES
                (10, 100, 10, 5, 'CONFIRMADA'),
                (11, 100, 10, 6, 'CONFIRMADA'),
                (12, 999, 10, 5, 'LIBERADA'),
                (13, 200, 10, 7, 'ACTIVA')"""
            )
        )

        assert cancelacion_service.verificar_consistencia_reservas(db) == []

        db.execute(text("UPDATE tiquete SET estado='CANCELADO' WHERE id_tiquete=1"))
        inconsistencias = cancelacion_service.verificar_consistencia_reservas(db)
        assert inconsistencias == [
            {
                "id_tiquete": 1,
                "id_compra": 100,
                "id_viaje": 10,
                "id_silla": 5,
                "estado_tiquete": "CANCELADO",
                "id_reserva": 10,
                "estado_reserva": "CONFIRMADA",
            }
        ]

        reserva_repo.liberar_confirmada(db, 100, 10, 5)

        estados = {
            row["id_reserva"]: row["estado"]
            for row in db.execute(text("SELECT id_reserva, estado FROM reserva_silla")).mappings()
        }
        assert estados == {
            10: "LIBERADA",
            11: "CONFIRMADA",
            12: "LIBERADA",
            13: "ACTIVA",
        }
        assert cancelacion_service.verificar_consistencia_reservas(db) == []
