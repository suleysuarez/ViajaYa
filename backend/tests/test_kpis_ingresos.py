"""Pruebas unitarias de la fórmula oficial de ingresos y KPIs (tarea B4).

Todos los escenarios usan repositorios mockeados con datos controlados; no
requieren PostgreSQL ni Clerk. La regla de negocio completa vive en
docs/kpis-ingresos.md y en el docstring de app.services.gestion.indicadores.
"""

from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.clerk import administrador
from app.repositories import gestion as repo
from app.routers.gestion import router
from app.routers.programacion.viajes import conexion
from app.services import gestion as service

DESDE = date(2027, 2, 1)
HASTA = date(2027, 2, 28)
OTRO_PERIODO_DESDE = date(2027, 3, 1)
OTRO_PERIODO_HASTA = date(2027, 3, 31)


def test_venta_sin_cancelacion(monkeypatch):
    # Tres tiquetes activos de una compra pagada: $40.000 + $35.000 + $25.000.
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 0, "reembolsos": Decimal("0")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=2))
    kpis = service.indicadores(Mock(), DESDE, HASTA)
    assert kpis.ventas_brutas == Decimal("100000")
    assert kpis.reembolsos == Decimal("0")
    assert kpis.ingresos_netos == Decimal("100000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("50000")


@pytest.mark.parametrize(
    "porcentaje,reembolso,esperado_neto",
    [
        (90, Decimal("90000"), Decimal("10000")),
        (50, Decimal("50000"), Decimal("50000")),
        (0, Decimal("0"), Decimal("100000")),
    ],
)
def test_cancelacion_con_reembolso(monkeypatch, porcentaje, reembolso, esperado_neto):
    # Venta de $100.000; la cancelación reembolsa el porcentaje acordado.
    # Los puntos no restan de los ingresos.
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": reembolso}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=2))
    kpis = service.indicadores(Mock(), DESDE, HASTA)
    assert kpis.ventas_brutas == Decimal("100000")
    assert kpis.reembolsos == reembolso
    assert kpis.ingresos_netos == esperado_neto
    assert kpis.ingreso_promedio_por_viaje == esperado_neto / 2


def test_compra_no_pagada_no_suma(monkeypatch):
    # Compras PENDIENTE / EXPIRADA / RECHAZADA no aportan ventas brutas
    # aunque el tiquete esté ACTIVO y exista un pago.
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("0")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 0, "reembolsos": Decimal("0")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=0))
    kpis = service.indicadores(Mock(), DESDE, HASTA)
    assert kpis.ventas_brutas == Decimal("0")
    assert kpis.reembolsos == Decimal("0")
    assert kpis.ingresos_netos == Decimal("0")
    assert kpis.ingreso_promedio_por_viaje == Decimal("0")


def test_venta_y_reembolso_en_periodos_distintos(monkeypatch):
    # Venta pagada en febrero ($100.000) y cancelación con reembolso en marzo.
    # Febrero: ingresos netos positivos. Marzo: sin ventas, reembolso del
    # período anterior, por tanto ingresos netos negativos (no se ocultan).
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": Decimal("0")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=2))
    kpis_feb = service.indicadores(Mock(), DESDE, HASTA)
    assert kpis_feb.ventas_brutas == Decimal("100000")
    assert kpis_feb.ingresos_netos == Decimal("100000")

    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("0")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": Decimal("100000")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=0))
    kpis_mar = service.indicadores(Mock(), OTRO_PERIODO_DESDE, OTRO_PERIODO_HASTA)
    assert kpis_mar.ventas_brutas == Decimal("0")
    assert kpis_mar.reembolsos == Decimal("100000")
    assert kpis_mar.ingresos_netos == Decimal("-100000")
    assert kpis_mar.ingreso_promedio_por_viaje == Decimal("0")


def test_ingreso_promedio_cero_sin_viajes_con_ventas(monkeypatch):
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 0, "reembolsos": Decimal("0")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=0))
    kpis = service.indicadores(Mock(), DESDE, HASTA)
    assert kpis.ingresos_netos == Decimal("100000")
    assert kpis.ingreso_promedio_por_viaje == Decimal("0")


def test_periodo_invalido_no_consulta(monkeypatch):
    consultar = Mock()
    monkeypatch.setattr(repo, "ventas_brutas_periodo", consultar)
    with pytest.raises(HTTPException) as exc:
        service.indicadores(Mock(), date(2027, 3, 2), date(2027, 3, 1))
    assert exc.value.status_code == 422
    consultar.assert_not_called()


def test_endpoint_kpis_devuelve_tres_cifras_por_separado(monkeypatch):
    monkeypatch.setattr(repo, "ventas_brutas_periodo", Mock(return_value=Decimal("100000")))
    monkeypatch.setattr(
        repo,
        "cancelaciones_periodo",
        Mock(return_value={"cancelaciones": 1, "reembolsos": Decimal("30000")}),
    )
    monkeypatch.setattr(repo, "viajes_con_ventas_periodo", Mock(return_value=5))

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: Mock()
    client = TestClient(app)
    response = client.get(
        "/venta/admin/kpis?desde=2027-02-01&hasta=2027-02-28"
    )
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "ventas_brutas",
        "reembolsos",
        "ingresos_netos",
        "ingreso_promedio_por_viaje",
    }
    assert body["ventas_brutas"] == "100000"
    assert body["reembolsos"] == "30000"
    assert body["ingresos_netos"] == "70000"
    assert body["ingreso_promedio_por_viaje"] == "14000"
