"""Pruebas de límites configurables de compras pendientes y sillas reservadas."""

from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, text

from app.core.config import Settings, settings
from app.repositories.venta import compra as compra_repo
from app.repositories.venta import operaciones as ops
from app.services.venta import reserva_service


def test_configuracion_limites_por_defecto_y_env(monkeypatch) -> None:
    por_defecto = Settings(_env_file=None)
    assert por_defecto.max_compras_pendientes_usuario == 2
    assert por_defecto.max_sillas_reservadas_usuario == 5

    monkeypatch.setenv("MAX_COMPRAS_PENDIENTES_USUARIO", "4")
    monkeypatch.setenv("MAX_SILLAS_RESERVADAS_USUARIO", "8")
    personalizada = Settings(_env_file=None)
    assert personalizada.max_compras_pendientes_usuario == 4
    assert personalizada.max_sillas_reservadas_usuario == 8


@pytest.mark.parametrize(
    ("compras_actuales", "sillas_actuales", "nuevas_sillas"),
    [
        (0, 0, 1),  # por debajo de ambos límites
        (1, 2, 3),  # alcanza exactamente ambos límites (2 compras, 5 sillas)
        (0, 0, 5),  # alcanza exactamente límite de sillas en una compra
    ],
)
def test_reserva_permitida_por_debajo_o_en_el_limite(
    monkeypatch, compras_actuales: int, sillas_actuales: int, nuevas_sillas: int
) -> None:
    monkeypatch.setattr(settings, "max_compras_pendientes_usuario", 2)
    monkeypatch.setattr(settings, "max_sillas_reservadas_usuario", 5)

    ahora = datetime(2027, 1, 3, 8, 0)
    db = Mock()
    db.scalar.side_effect = [ahora, 99]
    pasajeros = [
        {"id_silla": idx + 1, "documento": f"100{idx}", "nombre": f"Pasajero {idx}"}
        for idx in range(nuevas_sillas)
    ]

    with (
        patch.object(ops, "bloquear_usuario") as bloquear,
        patch.object(
            ops,
            "pendientes_usuario",
            return_value={"compras": compras_actuales, "sillas": sillas_actuales},
        ),
        patch.object(ops, "primero", return_value={"id_bus": 1, "precio": Decimal(30000)}),
        patch.object(ops, "expirar"),
        patch.object(ops, "filas", return_value=[{"categoria": "ESTANDAR", "recargo": Decimal(0)}]),
        patch.object(ops, "crear_tiquete"),
        patch.object(ops, "crear_reserva"),
        patch.object(ops, "detalle", return_value={"id_compra": 99}),
    ):
        resultado = reserva_service.reservar(db, 7, 1, pasajeros)

    assert resultado == {"id_compra": 99}
    bloquear.assert_called_once_with(db, 7)


def test_bloquea_con_409_si_supera_limite_de_compras_pendientes(monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_compras_pendientes_usuario", 2)
    monkeypatch.setattr(settings, "max_sillas_reservadas_usuario", 10)

    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 3, 8, 0)

    with (
        patch.object(ops, "bloquear_usuario") as bloquear,
        patch.object(ops, "pendientes_usuario", return_value={"compras": 2, "sillas": 2}),
        patch.object(ops, "primero") as lock_viaje,
        patch.object(ops, "crear_compra") as crear_compra,
    ):
        with pytest.raises(HTTPException) as exc:
            reserva_service.reservar(db, 7, 1, [{"id_silla": 1, "documento": "1", "nombre": "A"}])

    assert exc.value.status_code == 409
    assert "2 compras pendientes" in str(exc.value.detail)
    bloquear.assert_called_once_with(db, 7)
    lock_viaje.assert_not_called()
    crear_compra.assert_not_called()


def test_bloquea_con_409_si_supera_limite_de_sillas_reservadas(monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_compras_pendientes_usuario", 5)
    monkeypatch.setattr(settings, "max_sillas_reservadas_usuario", 5)

    db = Mock()
    db.scalar.return_value = datetime(2027, 1, 3, 8, 0)
    pasajeros = [
        {"id_silla": 1, "documento": "1", "nombre": "A"},
        {"id_silla": 2, "documento": "2", "nombre": "B"},
    ]

    with (
        patch.object(ops, "bloquear_usuario") as bloquear,
        patch.object(ops, "pendientes_usuario", return_value={"compras": 1, "sillas": 4}),
        patch.object(ops, "primero") as lock_viaje,
        patch.object(ops, "crear_compra") as crear_compra,
    ):
        with pytest.raises(HTTPException) as exc:
            reserva_service.reservar(db, 7, 1, pasajeros)

    assert exc.value.status_code == 409
    assert "5 sillas reservadas activas" in str(exc.value.detail)
    bloquear.assert_called_once_with(db, 7)
    lock_viaje.assert_not_called()
    crear_compra.assert_not_called()


def test_compras_pagadas_liberadas_o_vencidas_no_cuentan_contra_el_limite(monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_compras_pendientes_usuario", 1)
    monkeypatch.setattr(settings, "max_sillas_reservadas_usuario", 2)

    ahora = datetime(2027, 1, 3, 10, 0)
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as db:
        db.execute(
            text(
                """CREATE TABLE compra (
                    id_compra INTEGER PRIMARY KEY,
                    id_usuario INTEGER NOT NULL,
                    estado TEXT NOT NULL
                )"""
            )
        )
        db.execute(
            text(
                """CREATE TABLE reserva_silla (
                    id_reserva INTEGER PRIMARY KEY,
                    id_compra INTEGER NOT NULL,
                    estado TEXT NOT NULL,
                    fecha_expiracion TIMESTAMP NOT NULL
                )"""
            )
        )

        # 1) Compra ya pagada con reservas CONFIRMADAS (no debe contar)
        db.execute(text("INSERT INTO compra VALUES (1, 7, 'PAGADA')"))
        db.execute(
            text(
                "INSERT INTO reserva_silla VALUES "
                "(10, 1, 'CONFIRMADA', :futuro), (11, 1, 'CONFIRMADA', :futuro)"
            ),
            {"futuro": ahora + timedelta(minutes=8)},
        )

        # 2) Compra liberada/rechazada con reserva LIBERADA (no debe contar)
        db.execute(text("INSERT INTO compra VALUES (2, 7, 'RECHAZADA')"))
        db.execute(
            text("INSERT INTO reserva_silla VALUES (12, 2, 'LIBERADA', :futuro)"),
            {"futuro": ahora + timedelta(minutes=8)},
        )

        # 3) Compra todavía en PENDIENTE pero con reserva ya vencida (no debe contar)
        db.execute(text("INSERT INTO compra VALUES (3, 7, 'PENDIENTE')"))
        db.execute(
            text("INSERT INTO reserva_silla VALUES (13, 3, 'ACTIVA', :pasado)"),
            {"pasado": ahora - timedelta(seconds=1)},
        )

        # 4) Compra pendiente activa de otro usuario (no debe contar para usuario 7)
        db.execute(text("INSERT INTO compra VALUES (4, 99, 'PENDIENTE')"))
        db.execute(
            text(
                "INSERT INTO reserva_silla VALUES "
                "(14, 4, 'ACTIVA', :futuro), (15, 4, 'ACTIVA', :futuro)"
            ),
            {"futuro": ahora + timedelta(minutes=8)},
        )

        resumen = compra_repo.pendientes_usuario(db, 7, ahora)
        assert resumen == {"compras": 0, "sillas": 0}

        # Como no cuentan pagadas/liberadas/vencidas, el usuario 7 puede reservar 2 sillas
        with (
            patch.object(ops, "bloquear_usuario"),
            patch.object(
                ops,
                "primero",
                return_value={"id_bus": 1, "precio": Decimal(30000)},
            ),
            patch.object(ops, "expirar"),
            patch.object(
                ops, "filas", return_value=[{"categoria": "ESTANDAR", "recargo": Decimal(0)}]
            ),
            patch.object(ops, "crear_compra", return_value=5),
            patch.object(ops, "crear_tiquete"),
            patch.object(ops, "crear_reserva"),
            patch.object(ops, "detalle", return_value={"id_compra": 5}),
            patch.object(db, "scalar", return_value=ahora),
        ):
            ok = reserva_service.reservar(
                db,
                7,
                1,
                [
                    {"id_silla": 1, "documento": "1", "nombre": "A"},
                    {"id_silla": 2, "documento": "2", "nombre": "B"},
                ],
            )
        assert ok == {"id_compra": 5}

        # Ahora insertamos esa compra pendiente activa vigente y validamos el bloqueo en 409
        db.execute(text("INSERT INTO compra VALUES (5, 7, 'PENDIENTE')"))
        db.execute(
            text(
                "INSERT INTO reserva_silla VALUES "
                "(16, 5, 'ACTIVA', :futuro), (17, 5, 'ACTIVA', :futuro)"
            ),
            {"futuro": ahora + timedelta(minutes=10)},
        )
        assert compra_repo.pendientes_usuario(db, 7, ahora) == {"compras": 1, "sillas": 2}

        with (
            patch.object(ops, "bloquear_usuario"),
            patch.object(db, "scalar", return_value=ahora),
        ):
            with pytest.raises(HTTPException) as exc:
                reserva_service.reservar(
                    db, 7, 1, [{"id_silla": 3, "documento": "3", "nombre": "C"}]
                )
        assert exc.value.status_code == 409
