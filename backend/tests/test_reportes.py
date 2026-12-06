"""Pruebas de informes sin Neon, Clerk ni operaciones de escritura."""

from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from unittest.mock import Mock

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from app.core.clerk import administrador
from app.core.database import conexion
from app.repositories import reportes as repo
from app.routers.reportes import router
from app.services import reportes as service

D = date(2026, 12, 1)


@pytest.mark.parametrize("tipo", list(service.REPORTES))
@pytest.mark.parametrize("formato", ["pdf", "xlsx"])
def test_archivos_vacios_validos(monkeypatch, tipo, formato):
    consulta = Mock(return_value=[])
    monkeypatch.setattr(repo, "consultar", consulta)
    data = service.generar(Mock(), tipo, formato, D, D)
    if formato == "pdf":
        assert data.startswith(b"%PDF-")
    else:
        wb = load_workbook(BytesIO(data))
        assert wb.sheetnames == ["Reporte", "Resumen", "Datos"]
        assert wb["Datos"].max_row == 1


def test_financiero_y_numeros(monkeypatch):
    rows = [
        {"fecha": datetime(2026, 12, 1, 8), "concepto": "Pago aprobado",
         "referencia": 1, "compra": 2, "metodo": "PSE", "valor": Decimal("50000.50")},
        {"fecha": datetime(2026, 12, 1, 9), "concepto": "Reembolso",
         "referencia": 3, "compra": 2, "metodo": "-", "valor": Decimal("-25000.25")},
    ]
    monkeypatch.setattr(repo, "consultar", Mock(return_value=rows))
    wb = load_workbook(BytesIO(service.generar(Mock(), "financiero", "xlsx", D, D)))
    assert wb["Datos"]["F2"].value == 50000.50
    assert wb["Datos"]["F3"].value == -25000.25
    resumen = {row[0].value: row[1].value for row in wb["Resumen"].iter_rows()}
    assert resumen["Neto del período"] == 25000.25


def test_excel_texto_no_es_formula(monkeypatch):
    monkeypatch.setattr(repo, "consultar", Mock(return_value=[{
        "cliente": 10000000000000001, "nombre": "=1+1", "apellido": "Pérez",
        "correo": "cliente@example.invalid", "fecha": datetime(2026, 12, 1), "puntos": 2,
    }]))
    wb = load_workbook(BytesIO(service.generar(Mock(), "clientes", "xlsx", D, D)))
    assert wb["Datos"]["B2"].data_type == "s"
    assert wb["Datos"]["B2"].value == "=1+1"
    assert wb["Datos"]["A2"].value == "10000000000000001"


def test_rechaza_periodo_invalido(monkeypatch):
    consulta = Mock()
    monkeypatch.setattr(repo, "consultar", consulta)
    with pytest.raises(HTTPException) as exc:
        service.generar(Mock(), "ventas", "pdf", D, date(2026, 11, 30))
    assert exc.value.status_code == 422
    consulta.assert_not_called()


def test_rechaza_exceso_de_filas(monkeypatch):
    monkeypatch.setattr(repo, "consultar", Mock(return_value=[{}] * (service.MAX_FILAS + 1)))
    with pytest.raises(HTTPException) as exc:
        service.generar(Mock(), "ventas", "pdf", D, D)
    assert exc.value.status_code == 422


def test_cliente_no_admite_filtro_de_viaje(monkeypatch):
    consulta = Mock()
    monkeypatch.setattr(repo, "consultar", consulta)
    with pytest.raises(HTTPException) as exc:
        service.generar(Mock(), "clientes", "xlsx", D, D, viaje=1)
    assert exc.value.status_code == 422
    consulta.assert_not_called()


@pytest.mark.parametrize("tipo", list(service.REPORTES))
def test_consulta_parametrizada(monkeypatch, tipo):
    query = Mock(return_value=[])
    monkeypatch.setattr(repo, "filas", query)
    db = Mock()
    assert repo.consultar(db, tipo, D, D, None, None, None, 5001) == []
    assert query.call_args.kwargs["desde"] == D
    assert query.call_args.kwargs["limite"] == 5001
    assert "LIMIT :limite" in query.call_args.args[1]


def test_endpoint_admin_y_descarga(monkeypatch):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[administrador] = lambda: {"rol": "ADMINISTRADOR"}
    app.dependency_overrides[conexion] = lambda: Mock()
    monkeypatch.setattr(repo, "consultar", Mock(return_value=[]))
    client = TestClient(app)
    path = "/admin/reportes/ventas?formato=pdf&desde=2026-12-01&hasta=2026-12-01"
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["cache-control"] == "no-store"
    assert response.content.startswith(b"%PDF-")
    assert client.get(path.replace("ventas", "invalido")).status_code == 422

    def denegar():
        raise HTTPException(403, "Solo administradores")

    app.dependency_overrides[administrador] = denegar
    assert client.get(path).status_code == 403


@pytest.mark.parametrize("tipo", list(service.REPORTES))
def test_pdf_con_datos(monkeypatch, tipo):
    row = {}
    for key, _, kind in service.REPORTES[tipo][2]:
        if kind == "fecha":
            row[key] = datetime(2026, 12, 1, 12)
        elif kind in {"numero", "id"}:
            row[key] = 1
        elif kind == "cop":
            row[key] = Decimal("12000.25")
        else:
            row[key] = "Prueba & texto <válido>"
    if tipo == "ventas":
        row["estado"] = "PAGADA"
    if tipo == "financiero":
        row["concepto"] = "Pago aprobado"
    monkeypatch.setattr(repo, "consultar", Mock(return_value=[row] * 80))
    data = service.generar(Mock(), tipo, "pdf", D, D)
    assert data.startswith(b"%PDF-")
    assert data.count(b"/Type /Page\n") >= 2
