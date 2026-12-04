"""Regresiones de las transacciones de venta sin conectarse a PostgreSQL."""

from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from fastapi import HTTPException

from app.models import Base
from app.repositories.venta import operaciones as ops


def test_modelos_registrados() -> None:
    assert len(Base.metadata.tables) == 14
    assert "uso_asistente" in Base.metadata.tables
    assert "conversacion_asistente" in Base.metadata.tables
    assert "mensaje_asistente" in Base.metadata.tables
    assert "clerk_user_id" in Base.metadata.tables["usuario"].c


@pytest.mark.parametrize(
    "pasajeros", [[], [{"id_silla": 1}] * 2, [{"id_silla": n} for n in range(6)]]
)
def test_reserva_rechaza_cantidad_y_duplicados(pasajeros: list) -> None:
    db = Mock()
    with pytest.raises(HTTPException) as exc:
        ops.reservar(db, 1, 2, pasajeros)
    assert exc.value.status_code == 422
    db.execute.assert_not_called()


def test_silla_ocupada_sin_venta() -> None:
    db = Mock()
    with (
        patch.object(ops, "bloquear_usuario"),
        patch.object(ops, "pendientes_usuario", return_value={"compras": 0, "sillas": 0}),
        patch.object(ops, "primero", return_value={"id_bus": 1, "precio": Decimal(10)}),
        patch.object(ops, "expirar"),
        patch.object(ops, "filas", return_value=[]),
    ):
        with pytest.raises(HTTPException) as exc:
            ops.reservar(db, 1, 2, [{"id_silla": 3}])
        assert exc.value.status_code == 409
    db.execute.assert_not_called()


def test_precio_con_recargo_y_reserva_diez_minutos(monkeypatch) -> None:
    monkeypatch.setenv("RESERVA_MINUTOS", "10")
    db = Mock()
    db.scalar.side_effect = [datetime(2027, 1, 3, 8), 19]
    with (
        patch.object(ops, "bloquear_usuario"),
        patch.object(ops, "pendientes_usuario", return_value={"compras": 0, "sillas": 0}),
        patch.object(ops, "primero", return_value={"id_bus": 1, "precio": Decimal(32000)}),
        patch.object(ops, "expirar"),
        patch.object(
            ops, "filas", return_value=[{"categoria": "PREFERENCIAL", "recargo": Decimal(6000)}]
        ),
        patch.object(ops, "detalle", return_value={"id_compra": 19}),
    ):
        data = ops.reservar(db, 2, 1, [{"id_silla": 1, "documento": "DEMO", "nombre": "Ana"}])
    assert data["id_compra"] == 19
    args = db.execute.call_args.args[1]
    assert args["valor"] == 38000
    assert args["clase"] == "PREMIUM"
    assert args["recargo"] == 6000
    assert (args["vence"] - args["n"]).total_seconds() == 600


def test_pago_rechazado_puede_reintentarse() -> None:
    db = Mock()
    db.scalar.side_effect = [False, 20]
    with (
        patch.object(
            ops, "compra", return_value={"estado": "PENDIENTE", "total": Decimal("38000.99")}
        ),
        patch.object(ops, "pago_pendiente", return_value=None),
        patch.object(ops, "primero", return_value={"estado": "RECHAZADO"}),
    ):
        result = ops.pagar(db, 1, 2, "PSE")
    assert result["simulado"]
    db.execute.assert_not_called()


def test_pago_vencido_no_otorga_puntos() -> None:
    db = Mock()
    db.scalar.return_value = True
    with patch.object(ops, "compra", return_value={"estado": "PENDIENTE"}):
        with pytest.raises(HTTPException) as exc:
            ops.pagar(db, 1, 2, "PSE")
    assert exc.value.status_code == 410
    db.execute.assert_not_called()


def test_pago_aprobado_acumula_puntos(monkeypatch) -> None:
    monkeypatch.setenv("PUNTOS_POR_PESOS", "1000")
    db = Mock()
    db.scalar.side_effect = [False, 20]
    with (
        patch.object(ops, "compra", return_value={"estado": "PENDIENTE", "total": Decimal(38500)}),
        patch.object(ops, "pago_pendiente", return_value=None),
        patch.object(ops, "primero", return_value={"estado": "APROBADO"}),
    ):
        result = ops.pagar(db, 1, 2, "PSE")
    assert result["estado"] == "APROBADO"
    assert db.execute.call_args_list[1].args[1] == {"p": 38, "u": 2}
