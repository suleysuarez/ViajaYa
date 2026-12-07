"""Pruebas del comprobante PDF de ViajaYa."""

import re
from datetime import datetime
from decimal import Decimal

import pytest

from app.services.venta.tiquete_pdf_service import generar_comprobante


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


def test_genera_pdf_con_comprobante_de_pago_aprobado() -> None:
    pdf = generar_comprobante(compra_pagada())

    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 1000
    media_box = re.search(rb"/MediaBox\s+\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", pdf)
    assert media_box is not None
    assert float(media_box.group(1)) == pytest.approx(439.37, abs=0.02)
    assert float(media_box.group(2)) == pytest.approx(603.78, abs=0.02)


def test_no_genera_comprobante_si_no_hay_pago_aprobado() -> None:
    compra = compra_pagada()
    compra["pagos"][0]["estado"] = "RECHAZADO"

    with pytest.raises(ValueError, match="pago aprobado"):
        generar_comprobante(compra)


def test_no_genera_comprobante_sin_tiquetes_activos() -> None:
    compra = compra_pagada()
    compra["tiquetes"][0]["estado"] = "CANCELADO"

    with pytest.raises(ValueError, match="tiquetes activos"):
        generar_comprobante(compra)
