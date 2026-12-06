from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook

from app.services.indicadores_export import _excel, _pdf, _sections


def test_excel_con_estadisticas_anidadas():
    data = {
        "ventas_brutas": Decimal("150000"),
        "estadisticas_ventas": {"categorias": [{"categoria": "GENERAL", "cantidad": 5}]},
    }

    content = _excel(_sections(data), {"Desde": "2026-01-01"})
    workbook = load_workbook(BytesIO(content))

    assert workbook["Resumen ejecutivo"]["D4"].value == "2026-01-01"
    assert len([ws for ws in workbook if ws.sheet_state == "visible"]) == 8

    for name in workbook.sheetnames:
        assert len(name) <= 31
        assert not any(c in name for c in "/\\:*?[]")

    sheet = workbook["Fuente 01"]

    assert sheet["A2"].value == "GENERAL"
    assert sheet["B2"].value == 5


def test_excel_conserva_valores_numericos():
    data = {"ventas_brutas": Decimal("150000.50")}

    content = _excel(_sections(data), {})
    workbook = load_workbook(BytesIO(content))

    assert any(
        cell.value == 150000.50
        for row in workbook["Ventas y pagos"].iter_rows()
        for cell in row
    )


def test_pdf_con_estadisticas_anidadas():
    data = {"estadisticas_ventas": {"categorias": [{"categoria": "GENERAL", "cantidad": 5}]}}

    content = _pdf(_sections(data), {"Desde": "2026-01-01"}, data)

    assert content.startswith(b"%PDF-")
    assert content.rstrip().endswith(b"%%EOF")
    assert len(content) > 1000
