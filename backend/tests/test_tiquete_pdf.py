"""Pruebas del comprobante PDF de ViajaYa."""

from datetime import datetime
from decimal import Decimal

import pytest
from reportlab.platypus import SimpleDocTemplate as ReportLabSimpleDocTemplate

from app.services.venta import tiquete_pdf_service


def compra_pagada() -> dict:
    return {
        "id_compra": 412,
        "fecha_compra": datetime(2026, 12, 6, 15, 8),
        "total": Decimal("28000.00"),
        "pagos": [{
            "estado": "APROBADO",
            "metodo": "PSE",
            "entidad": "BANCOLOMBIA",
            "fecha": datetime(2026, 12, 6, 15, 8),
        }],
        "tiquetes": [{
            "id_tiquete": 12,
            "codigo": "VY00000412",
            "estado": "ACTIVO",
            "nombre_pasajero": "Camila Andrea Rodríguez",
            "numero_silla": 12,
            "origen": "Pamplona",
            "destino": "Cúcuta",
            "salida": datetime(2026, 12, 6, 6, 30),
            "valor": Decimal("28000.00"),
        }],
    }


def test_genera_pdf_con_comprobante_de_pago_aprobado(monkeypatch) -> None:
    page_sizes = []

    class RecordingDocTemplate(ReportLabSimpleDocTemplate):
        def __init__(self, *args, **kwargs):
            page_sizes.append(kwargs["pagesize"])
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(tiquete_pdf_service, "SimpleDocTemplate", RecordingDocTemplate)
    pdf = tiquete_pdf_service.generar_comprobante(compra_pagada())

    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000
    assert page_sizes[0][0] == pytest.approx(155 * 72 / 25.4)
    assert page_sizes[0][1] == pytest.approx(213 * 72 / 25.4)


def test_no_genera_comprobante_si_no_hay_pago_aprobado() -> None:
    compra = compra_pagada()
    compra["pagos"][0]["estado"] = "RECHAZADO"

    with pytest.raises(ValueError, match="pago aprobado"):
        tiquete_pdf_service.generar_comprobante(compra)


def test_no_genera_comprobante_sin_tiquetes_activos() -> None:
    compra = compra_pagada()
    compra["tiquetes"][0]["estado"] = "CANCELADO"

    with pytest.raises(ValueError, match="tiquetes activos"):
        tiquete_pdf_service.generar_comprobante(compra)
