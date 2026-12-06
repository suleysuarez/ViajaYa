from decimal import Decimal
from io import BytesIO

from openpyxl import load_workbook

from app.services.indicadores_export import (
    _excel,
    _pdf,
    _pdf_column_widths,
    _pdf_table_groups,
    _sections,
)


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


def test_pdf_anchos_adaptados_al_contenido():
    columns = ["ID", "Descripcion de la ruta", "Total"]
    rows = [[1, "Pamplona - San Jose de Cucuta", 50000]]

    widths = _pdf_column_widths(columns, rows, 750)

    assert len(widths) == len(columns)
    assert all(w > 0 for w in widths)
    assert abs(sum(widths) - 750) < 0.001
    assert widths[1] > widths[0]


def test_pdf_division_conserva_columnas_y_datos():
    columns = [f"Columna {i}" for i in range(20)]
    rows = [list(range(20)), list(range(20, 40))]

    groups = list(_pdf_table_groups(columns, rows))

    assert len(groups) == 3
    assert all(len(c) <= 8 for c, _ in groups)
    assert all(c[0] == columns[0] for c, _ in groups)

    recovered = [columns[0]]

    for group_columns, group_rows in groups:
        recovered.extend(group_columns[1:])

        for index, row in enumerate(group_rows):
            assert row == [
                rows[index][columns.index(c)]
                for c in group_columns
            ]

    assert recovered == columns


def test_pdf_tabla_extensa():
    columns = [f"Indicador administrativo {i}" for i in range(25)]
    rows = [list(range(25)) for _ in range(80)]

    content = _pdf(
        [("Desglose temporal", columns, rows)],
        {"Desde": "2026-01-01"},
        {},
    )

    assert content.startswith(b"%PDF-")
    assert content.rstrip().endswith(b"%%EOF")
