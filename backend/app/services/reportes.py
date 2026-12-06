"""Generación de archivos y reglas de los informes de ViajaYa."""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from fastapi import HTTPException
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle
from sqlalchemy.engine import Connection

from app.repositories import reportes as repo

MAX_FILAS = 5000
MAX_DIAS = 366
AZUL = "173B5B"
BOGOTA = timezone(timedelta(hours=-5))
# Clave, encabezado y tipo de columna. Los importes se mantienen numéricos en Excel.
REPORTES = {
    "ventas": ("Ventas y compras", "Fecha de compra; incluye todos los estados.", [
        ("compra", "Compra", "id"), ("fecha", "Fecha", "fecha"),
        ("cliente", "Cliente ID", "id"), ("estado", "Estado", "texto"),
        ("tiquetes", "Tiquetes", "numero"), ("total", "Valor compra (COP)", "cop"),
        ("puntos", "Puntos", "numero"),
    ]),
    "viajes": ("Programación de viajes", "Fecha de salida; todos los estados.", [
        ("viaje", "Viaje", "id"), ("origen", "Origen", "texto"),
        ("destino", "Destino", "texto"), ("fecha", "Fecha", "fecha"),
        ("hora", "Hora", "fecha"), ("placa", "Bus", "texto"),
        ("conductor", "Conductor", "texto"), ("precio", "Tarifa (COP)", "cop"),
        ("estado", "Estado", "texto"),
    ]),
    "pasajeros": ("Listado de pasajeros", "Fecha de salida; solo tiquetes activos.", [
        ("viaje", "Viaje", "id"), ("origen", "Origen", "texto"),
        ("destino", "Destino", "texto"), ("fecha", "Fecha", "fecha"),
        ("hora", "Hora", "fecha"), ("pasajero", "Pasajero", "texto"),
        ("silla", "Silla", "numero"), ("clase", "Clase", "texto"),
        ("codigo", "Código", "texto"), ("estado", "Estado", "texto"),
    ]),
    "financiero": ("Movimientos financieros", "Pagos simulados aprobados y reembolsos por fecha.", [
        ("fecha", "Fecha", "fecha"), ("concepto", "Concepto", "texto"),
        ("referencia", "Referencia ID", "id"), ("compra", "Compra", "id"),
        ("metodo", "Método", "texto"), ("valor", "Valor (COP)", "cop"),
    ]),
    "ocupacion": ("Ocupación por viaje", "Tiquetes activos actuales; excluye viajes cancelados.", [
        ("viaje", "Viaje", "id"), ("origen", "Origen", "texto"),
        ("destino", "Destino", "texto"), ("fecha", "Fecha", "fecha"),
        ("placa", "Bus", "texto"), ("capacidad", "Capacidad", "numero"),
        ("vendidas", "Vendidas", "numero"), ("ocupacion", "Ocupación %", "numero"),
        ("estado", "Estado", "texto"),
    ]),
    "clientes": ("Clientes registrados", "Fecha de registro; puntos acumulados actuales.", [
        ("cliente", "Cliente ID", "id"), ("nombre", "Nombre", "texto"),
        ("apellido", "Apellido", "texto"), ("correo", "Correo", "texto"),
        ("fecha", "Registro", "fecha"), ("puntos", "Puntos", "numero"),
    ]),
}


def _resumen(tipo, rows):
    def total(key):
        """Calcula el total utilizado en el resumen del reporte."""
        return sum((Decimal(str(row[key] or 0)) for row in rows), Decimal(0))

    items = [("Registros", len(rows), "numero")]
    if tipo == "ventas":
        pagadas = sum((Decimal(str(r["total"])) for r in rows if r["estado"] == "PAGADA"),
                      Decimal(0))
        items += [("Tiquetes registrados", total("tiquetes"), "numero"),
                  ("Valor compras pagadas (no neto)", pagadas, "cop")]
    elif tipo == "financiero":
        pagos = sum((Decimal(str(r["valor"])) for r in rows
                     if r["concepto"] == "Pago aprobado"), Decimal(0))
        reembolsos = -sum((Decimal(str(r["valor"])) for r in rows
                          if r["concepto"] == "Reembolso"), Decimal(0))
        items += [("Pagos aprobados", pagos, "cop"), ("Reembolsos", reembolsos, "cop"),
                  ("Neto del período", pagos - reembolsos, "cop")]
    elif tipo == "ocupacion":
        capacidad, vendidas = total("capacidad"), total("vendidas")
        items += [("Capacidad total", capacidad, "numero"), ("Vendidas", vendidas, "numero"),
                  ("Ocupación ponderada (%)", round(100 * vendidas / capacidad, 2)
                   if capacidad else 0, "numero")]
    elif tipo == "clientes":
        items += [("Puntos acumulados", total("puntos"), "numero")]
    return items


def _texto(value, kind):
    if value is None:
        return "—"
    if kind == "cop":
        return f"$ {Decimal(str(value)):,.2f}".translate(str.maketrans(",.", ".,"))
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d/%m/%Y")
    if isinstance(value, time):
        return value.strftime("%H:%M")
    return str(value)


def _celda(cell, value, kind):
    if value is None:
        return
    if kind in {"id", "texto"}:
        # Evita fórmulas inyectadas y pérdida de precisión de identificadores.
        cell.value = str(value)
        cell.data_type = "s"
    else:
        cell.value = value
        if kind == "cop":
            cell.number_format = '"$" #,##0.00'
        elif isinstance(value, datetime):
            cell.number_format = "dd/mm/yyyy hh:mm"
        elif isinstance(value, date):
            cell.number_format = "dd/mm/yyyy"
        elif isinstance(value, time):
            cell.number_format = "hh:mm"



def _graficas_excel(summary, tipo, rows):
    from collections import Counter

    from openpyxl.chart import BarChart, DoughnutChart, Reference
    from openpyxl.chart.series import DataPoint

    if not rows:
        return

    palette = ["173B5B", "41667E", "85B4CE", "B0D4E4"]
    specs = []

    if tipo == "ventas":
        counts = Counter(r["estado"] for r in rows)
        specs.append(("Compras por estado", counts, "donut"))

        values = {}
        for r in rows:
            if r["estado"] == "PAGADA":
                key = r["fecha"].strftime("%d/%m/%Y")
                values[key] = values.get(key, 0) + float(r["total"])
        specs.append(("Compras pagadas por fecha (COP)", values, "bar"))

    elif tipo == "viajes":
        counts = Counter(
            f'{r["origen"]} - {r["destino"]}' for r in rows
        )
        specs.append(("Viajes por ruta", counts, "bar"))
        specs.append((
            "Viajes por estado",
            Counter(r["estado"] for r in rows),
            "donut"
        ))

    elif tipo == "pasajeros":
        specs.append((
            "Pasajeros por clase",
            Counter(r["clase"] for r in rows),
            "donut"
        ))
        specs.append((
            "Pasajeros por ruta",
            Counter(
                f'{r["origen"]} - {r["destino"]}' for r in rows
            ),
            "bar"
        ))

    elif tipo == "financiero":
        concepts = {}
        methods = {}

        for r in rows:
            key = r["concepto"]
            concepts[key] = concepts.get(key, 0) + float(r["valor"])

            if key == "Pago aprobado":
                method = r["metodo"]
                methods[method] = methods.get(method, 0) + float(r["valor"])

        specs.append(("Movimientos financieros (COP)", concepts, "bar"))
        specs.append(("Pagos aprobados por metodo", methods, "donut"))

    elif tipo == "ocupacion":
        capacities = {}
        sold = {}

        for r in rows:
            key = f'{r["origen"]} - {r["destino"]}'
            capacities[key] = capacities.get(key, 0) + float(r["capacidad"] or 0)
            sold[key] = sold.get(key, 0) + float(r["vendidas"] or 0)

        rates = {
            key: round(100 * sold[key] / value, 2)
            for key, value in capacities.items()
            if value > 0
        }

        specs.append(("Ocupacion ponderada por ruta (%)", rates, "bar"))

    elif tipo == "clientes":
        specs.append((
            "Registros por fecha",
            Counter(r["fecha"].strftime("%d/%m/%Y") for r in rows),
            "bar"
        ))

    position = 0

    for chart_title, values, chart_type in specs:
        items = [
            (str(key), float(value))
            for key, value in values.items()
        ]

        if chart_type == "donut":
            items = [(k, v) for k, v in items if v > 0]
        else:
            items = sorted(
                items,
                key=lambda item: abs(item[1]),
                reverse=True
            )[:10]

        if not items:
            continue

        col = 27 + position * 2

        summary.cell(1, col, "Categoria")
        summary.cell(1, col + 1, "Valor")

        for i, (label, value) in enumerate(items, 2):
            cell = summary.cell(i, col, label)
            cell.data_type = "s"
            summary.cell(i, col + 1, value)

        if chart_type == "donut":
            chart = DoughnutChart()
            chart.holeSize = 62
            chart.legend.position = "r"
            chart.legend.overlay = False

            from openpyxl.chart.label import DataLabelList

            chart.dLbls = DataLabelList()
            chart.dLbls.showCatName = False
            chart.dLbls.showVal = False
            chart.dLbls.showPercent = False
            chart.dLbls.showLegendKey = False
            chart.dLbls.showSerName = False
        else:
            chart = BarChart()
            chart.type = "bar"
            chart.legend = None

        chart.add_data(
            Reference(
                summary,
                min_col=col + 1,
                min_row=1,
                max_row=len(items) + 1
            ),
            titles_from_data=True
        )

        chart.set_categories(
            Reference(
                summary,
                min_col=col,
                min_row=2,
                max_row=len(items) + 1
            )
        )

        if chart_type == "donut":
            for i in range(len(items)):
                point = DataPoint(idx=i)
                point.graphicalProperties.solidFill = palette[i % len(palette)]
                chart.series[0].data_points.append(point)
        else:
            chart.series[0].graphicalProperties.solidFill = palette[0]
            chart.series[0].graphicalProperties.line.noFill = True

        chart.title = chart_title
        chart.width = 12
        chart.height = 8
        chart.visible_cells_only = False

        summary.column_dimensions[get_column_letter(col)].hidden = True
        summary.column_dimensions[get_column_letter(col + 1)].hidden = True

        anchor_col = chr(65 + position % 2)
        anchor_row = summary._resumen_end + 3 + (position // 2) * 18
        summary.add_chart(chart, f"{anchor_col}{anchor_row}")
        position += 1


def _excel_original(tipo, rows, periodo, filtros, generado):
    from openpyxl.drawing.image import Image as ExcelImage
    from openpyxl.styles import Border, Side

    titulo, nota, columnas = REPORTES[tipo]

    navy = "102C45"
    light = "DCEBF2"
    stripe = "F1F4F6"
    border = Side(style="thin", color="DCE5EA")

    wb = Workbook()
    ws = wb.active
    ws.title = "Datos"

    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = navy

    ws.append([col[1] for col in columnas])

    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.font = Font(name="Calibri", color="FFFFFF", bold=True, size=11)
        cell.alignment = Alignment(
            vertical="center", wrap_text=True
        )

    ws.row_dimensions[1].height = 30

    for i, row in enumerate(rows, 2):
        ws.row_dimensions[i].height = 20

        for j, (key, _, kind) in enumerate(columnas, 1):
            cell = ws.cell(i, j)
            _celda(cell, row[key], kind)

            color = navy

            if kind == "cop" and row[key] is not None:
                if Decimal(str(row[key])) < 0:
                    color = "BE1740"

            cell.font = Font(
                name="Calibri",
                size=10,
                color=color,
                bold=kind == "cop"
            )

            cell.fill = PatternFill(
                "solid",
                fgColor=stripe if i % 2 else "FFFFFF"
            )

            cell.border = Border(bottom=border)

            cell.alignment = Alignment(
                vertical="center",
                horizontal="right" if kind in {"cop", "numero"} else "left",
                wrap_text=True
            )

    for j, (key, label, kind) in enumerate(columnas, 1):
        width = max(
            [len(label) + 3, 15] +
            [len(_texto(r[key], kind)) + 2 for r in rows]
        )

        ws.column_dimensions[get_column_letter(j)].width = min(48, width)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.print_title_rows = "1:1"

    summary = wb.create_sheet("Resumen", 0)
    summary.sheet_view.showGridLines = False
    summary.sheet_properties.tabColor = light

    summary.append(["ViajaYa | " + titulo])
    summary.merge_cells("A1:B1")
    summary["A1"].font = Font(
        name="Calibri", bold=True, color=navy, size=18
    )
    summary["A1"].alignment = Alignment(vertical="center")
    summary.row_dimensions[1].height = 45

    for label, value in [
        ("Per\u00edodo", periodo),
        ("Filtros", filtros),
        ("Generado (Colombia)", generado),
        ("Criterio", nota),
    ]:
        summary.append([label, value])

    for label, value, kind in _resumen(tipo, rows):
        summary.append([label])
        _celda(summary.cell(summary.max_row, 2), value, kind)

    last = summary.max_row
    summary._resumen_end = last

    summary.column_dimensions["A"].width = 65
    summary.column_dimensions["B"].width = 65
    summary.column_dimensions["C"].width = 3
    summary.column_dimensions["D"].width = 22

    for i in range(2, last + 1):
        summary.row_dimensions[i].height = 24

        for j in (1, 2):
            cell = summary.cell(i, j)

            cell.font = Font(
                name="Calibri",
                size=11,
                bold=j == 1 or i >= 6,
                color=navy
            )

            cell.fill = PatternFill(
                "solid",
                fgColor=light if i == last and i >= 6
                else stripe if i % 2 else "FFFFFF"
            )

            cell.border = Border(bottom=border)

            cell.alignment = Alignment(
                vertical="center",
                horizontal="right" if j == 2 and i >= 6 else "left",
                wrap_text=True
            )

    logo = Path(__file__).resolve().parents[1] / "assets" / "reportes-logo.png"

    if logo.is_file():
        image = ExcelImage(str(logo))
        scale = min(135 / image.width, 48 / image.height)
        image.width *= scale
        image.height *= scale
        summary.add_image(image, "D1")

    _graficas_excel(summary, tipo, rows)

    wb.active = 0
    out = BytesIO()
    wb.save(out)
    return out.getvalue()



def _excel(tipo, rows, periodo, filtros, generado):
    from openpyxl import load_workbook
    from openpyxl.drawing.image import Image as ExcelImage
    from openpyxl.styles import Border, Side
    from openpyxl.worksheet.page import PageMargins

    original = _excel_original(
        tipo, rows, periodo, filtros, generado
    )

    wb = load_workbook(BytesIO(original))

    titulo, nota, columnas = REPORTES[tipo]

    navy = "102C45"
    light = "DCEBF2"
    stripe = "F1F4F6"
    white = "FFFFFF"
    red = "BE1740"

    border = Side(style="thin", color="DCE5EA")

    ws = wb.create_sheet("Reporte", 0)
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 85
    ws.sheet_properties.tabColor = navy

    n = len(columnas)
    last_col = get_column_letter(n)

    for j, (key, label, kind) in enumerate(columnas, 1):
        width = max(
            [len(label) + 3, 15] +
            [len(_texto(r[key], kind)) + 2 for r in rows]
        )

        ws.column_dimensions[get_column_letter(j)].width = min(
            38, width
        )

    def section(row, title):
        ws.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=n
        )

        for j in range(1, n + 1):
            ws.cell(row, j).fill = PatternFill(
                "solid", fgColor=light
            )

        cell = ws.cell(row, 1)
        cell.value = title
        cell.font = Font(
            name="Calibri", size=11,
            bold=True, color=navy
        )

        cell.alignment = Alignment(
            vertical="center", indent=1
        )

        ws.row_dimensions[row].height = 24

    def merged_value(row, first, last, value,
                     bold=False, color=navy,
                     align="left", fill=white):

        if first < last:
            ws.merge_cells(
                start_row=row,
                start_column=first,
                end_row=row,
                end_column=last
            )

        for j in range(first, last + 1):
            ws.cell(row, j).fill = PatternFill(
                "solid", fgColor=fill
            )

        cell = ws.cell(row, first)
        cell.value = value

        if isinstance(value, str):
            cell.data_type = "s"

        cell.font = Font(
            name="Calibri",
            size=10,
            bold=bold,
            color=color
        )

        cell.alignment = Alignment(
            vertical="center",
            horizontal=align,
            wrap_text=True
        )

        return cell

    # Corporate header

    ws.merge_cells(
        start_row=1, start_column=3,
        end_row=1, end_column=n
    )

    cell = ws.cell(1, 3)
    cell.value = titulo.upper()

    cell.font = Font(
        name="Calibri",
        size=19,
        bold=True,
        color=navy
    )

    cell.alignment = Alignment(
        horizontal="right",
        vertical="center"
    )

    ws.row_dimensions[1].height = 43

    logo = (
        Path(__file__).resolve().parents[1]
        / "assets" / "reportes-logo.png"
    )

    if logo.is_file():
        img = ExcelImage(str(logo))
        scale = min(
            125 / img.width,
            42 / img.height
        )

        img.width *= scale
        img.height *= scale
        ws.add_image(img, "A1")
    else:
        ws["A1"] = "ViajaYa"
        ws["A1"].font = Font(
            bold=True, color=navy, size=16
        )

    for j in range(1, n + 1):
        ws.cell(1, j).border = Border(
            bottom=Side(
                style="medium", color=navy
            )
        )

    # General information

    half = n // 2

    for row, left_label, left_value, right_label, right_value in [
        (2, "Empresa", "ViajaYa", "Periodo", periodo),
        (3, "Generado (Colombia)", generado, "Registros", len(rows)),
    ]:

        merged_value(
            row, 1, 1, left_label,
            fill=stripe
        )

        merged_value(
            row, 2, half, left_value,
            bold=True
        )

        merged_value(
            row, half + 1, half + 1,
            right_label, fill=stripe
        )

        merged_value(
            row, half + 2, n,
            right_value, bold=True,
            align="right"
        )

        ws.row_dimensions[row].height = 32

    merged_value(4, 1, 1, "Filtros", fill=stripe)
    merged_value(4, 2, n, filtros)
    ws.row_dimensions[4].height = 28

    merged_value(5, 1, 1, "Criterio", fill=stripe)
    merged_value(5, 2, n, nota)
    ws.row_dimensions[5].height = 28

    # Data table

    section(7, "DESGLOSE DE DATOS")

    header_row = 8

    for j, (_, label, kind) in enumerate(columnas, 1):
        cell = ws.cell(header_row, j, label)

        cell.fill = PatternFill(
            "solid", fgColor=navy
        )

        cell.font = Font(
            name="Calibri", size=10,
            bold=True, color=white
        )

        cell.alignment = Alignment(
            vertical="center",
            horizontal=(
                "right" if kind in {"cop", "numero"}
                else "left"
            ),
            wrap_text=True
        )

    ws.row_dimensions[header_row].height = 30

    for i, row in enumerate(rows, header_row + 1):

        height = 20

        for j, (key, _, kind) in enumerate(columnas, 1):

            cell = ws.cell(i, j)
            _celda(cell, row[key], kind)

            color = navy

            if kind == "cop" and row[key] is not None:
                if Decimal(str(row[key])) < 0:
                    color = red

            cell.font = Font(
                name="Calibri",
                size=10,
                color=color,
                bold=kind == "cop"
            )

            cell.fill = PatternFill(
                "solid",
                fgColor=stripe if i % 2 == 0 else white
            )

            cell.border = Border(bottom=border)

            cell.alignment = Alignment(
                vertical="center",
                horizontal=(
                    "right"
                    if kind in {"cop", "numero"}
                    else "left"
                ),
                wrap_text=True
            )

            col_width = ws.column_dimensions[
                get_column_letter(j)
            ].width

            if len(_texto(row[key], kind)) > col_width:
                height = max(height, 32)

        ws.row_dimensions[i].height = height

    last_data = header_row + len(rows)

    if not rows:
        last_data += 1

        merged_value(
            last_data, 1, n,
            "No existen registros para los filtros seleccionados."
        )

    # Executive summary

    summary_start = last_data + 2

    section(summary_start, "RESUMEN EJECUTIVO")

    metrics = _resumen(tipo, rows)

    for i, (label, value, kind) in enumerate(
        metrics, summary_start + 1
    ):

        final = i == summary_start + len(metrics)
        fill = light if final else (
            stripe if i % 2 == 0 else white
        )

        merged_value(
            i, 1, n - 1, label,
            bold=final, fill=fill
        )

        cell = merged_value(
            i, n, n, value,
            bold=True, align="right",
            fill=fill
        )

        _celda(cell, value, kind)

        if kind == "cop" and value < 0:
            cell.font = Font(
                name="Calibri",
                size=10,
                bold=True,
                color=red
            )

        ws.row_dimensions[i].height = 23

    # Native Excel charts

    end_summary = summary_start + len(metrics)

    if rows:
        section(end_summary + 2, "GRAFICAS")

        source = wb["Resumen"]

        charts = list(source._charts)

        for chart in charts:
            source._charts.remove(chart)

        chart_row = end_summary + 4

        # Calculate available width for each chart.
        split = max(2, n // 2)

        left_width = sum(
            ws.column_dimensions[
                get_column_letter(j)
            ].width
            for j in range(1, split + 1)
        )

        right_width = sum(
            ws.column_dimensions[
                get_column_letter(j)
            ].width
            for j in range(split + 1, n + 1)
        )

        for index, chart in enumerate(charts):

            chart.width = max(
                8,
                min(
                    15,
                    (left_width if index % 2 == 0
                     else right_width) * 0.18
                )
            )

            chart.height = 7.5

            anchor_col = (
                "A" if index % 2 == 0
                else get_column_letter(split + 1)
            )

            anchor_row = chart_row + (index // 2) * 20

            ws.add_chart(
                chart,
                f"{anchor_col}{anchor_row}"
            )

        end_print = chart_row + (
            (len(charts) + 1) // 2
        ) * 20

    else:
        end_print = end_summary

    # Printing and navigation

    ws.freeze_panes = None

    if rows:
        ws.auto_filter.ref = (
            f"A{header_row}:{last_col}{last_data}"
        )

    ws.print_area = f"A1:{last_col}{end_print}"

    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.page_margins = PageMargins(
        left=.25, right=.25,
        top=.35, bottom=.35,
        header=.15, footer=.15
    )

    wb.active = 0

    out = BytesIO()
    wb.save(out)

    return out.getvalue()


def _pdf(tipo, rows, periodo, filtros, generado):
    from reportlab.lib.enums import TA_RIGHT
    from reportlab.platypus import KeepTogether, Table

    titulo, nota, columnas = REPORTES[tipo]

    out = BytesIO()

    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        leftMargin=36,
        rightMargin=36,
        topMargin=30,
        bottomMargin=42,
        title=f"ViajaYa | {titulo}"
    )

    width = doc.width - 12

    navy = colors.HexColor("#102C45")
    line = colors.HexColor("#D1E1E8")
    stripe = colors.HexColor("#F1F4F6")
    light = colors.HexColor("#E6F0F5")

    body = ParagraphStyle(
        "Body",
        fontName="Helvetica",
        fontSize=8.5,
        leading=10.5,
        textColor=navy,
        splitLongWords=False
    )

    head = ParagraphStyle(
        "Head",
        parent=body,
        fontName="Helvetica-Bold",
        textColor=colors.white
    )

    head_right = ParagraphStyle(
        "HeadRight",
        parent=head,
        alignment=TA_RIGHT
    )

    number = ParagraphStyle(
        "Number",
        parent=body,
        alignment=TA_RIGHT
    )

    money = ParagraphStyle(
        "Money",
        parent=number,
        fontName="Helvetica-Bold"
    )

    negative = ParagraphStyle(
        "Negative",
        parent=money,
        textColor=colors.HexColor("#BE1740")
    )

    title = ParagraphStyle(
        "Title",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=23,
        alignment=TA_RIGHT
    )

    meta = ParagraphStyle(
        "Meta",
        parent=body,
        fontSize=9,
        leading=13
    )

    section = ParagraphStyle(
        "Section",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=False
    )

    logo = Path(__file__).resolve().parents[1] / "assets" / "reportes-logo.png"

    logo_cell = Paragraph("<b>ViajaYa</b>", meta)

    if logo.is_file():
        img = Image(str(logo))
        scale = min(110 / img.imageWidth, 42 / img.imageHeight)
        img.drawWidth = img.imageWidth * scale
        img.drawHeight = img.imageHeight * scale
        img.hAlign = "LEFT"
        logo_cell = img

    header = Table(
        [[logo_cell, Paragraph(escape(titulo.upper()), title)]],
        colWidths=[width * .25, width * .75]
    )

    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), .8, line),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (-1, 0), (-1, 0), 0)
    ]))

    def metadata(label, value):
        return Paragraph(
            "<b>" + escape(label) + "</b><br/>" +
            escape(str(value)),
            meta
        )

    details = Table([
        [
            metadata("Empresa", "ViajaYa"),
            metadata("Per\u00edodo", periodo)
        ],
        [
            metadata("Generado (Colombia)", generado),
            metadata("Filtros", filtros)
        ],
        [
            metadata("Criterio", nota),
            ""
        ]
    ], colWidths=[width / 2] * 2)

    details.setStyle(TableStyle([
        ("SPAN", (0, 2), (1, 2)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
    ]))

    story = [
        header,
        Spacer(1, 10),
        details,
        Paragraph("DESGLOSE DE DATOS", section)
    ]

    if rows:
        data = [[
            Paragraph(
                escape(label),
                head_right if kind in {"numero", "cop"} else head
            )
            for _, label, kind in columnas
        ]]

        for row in rows:
            cells = []

            for key, _, kind in columnas:
                value = row[key]
                style = body

                if kind == "numero":
                    style = number

                if kind == "cop":
                    style = money

                    if value is not None and Decimal(str(value)) < 0:
                        style = negative

                cells.append(
                    Paragraph(escape(_texto(value, kind)), style)
                )

            data.append(cells)


        column_weights = {
            "viaje": .65,
            "compra": .8,
            "cliente": .8,
            "origen": 1.45,
            "destino": 1.45,
            "fecha": 1.3,
            "hora": .65,
            "placa": .85,
            "conductor": 1.7,
            "pasajero": 1.7,
            "correo": 2.3,
            "estado": 1.45,
            "precio": 1.35,
            "total": 1.4,
            "valor": 1.4,
            "silla": .6,
            "puntos": .75,
            "concepto": 1.5,
        }

        weights = [
            column_weights.get(key, 1)
            for key, _, _ in columnas
        ]

        table = LongTable(
            data,
            colWidths=[width * w / sum(weights) for w in weights],
            repeatRows=1,
            hAlign="CENTER"
        )

        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, stripe]),
            ("LINEBELOW", (0, 1), (-1, -1), .3, line),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4)
        ]))

        story.append(table)

    else:
        story.append(Paragraph(
            "No existen registros para los filtros seleccionados.",
            meta
        ))

    summary_rows = []

    for label, value, kind in _resumen(tipo, rows):
        summary_rows.append([
            Paragraph(escape(label), meta),
            Paragraph(escape(_texto(value, kind)), money)
        ])

    summary = Table(
        summary_rows,
        colWidths=[width * .70, width * .30]
    )

    summary.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), .4, line),
        ("BACKGROUND", (0, -1), (-1, -1), light),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    story.append(KeepTogether([
        Paragraph("RESUMEN EJECUTIVO", section),
        summary
    ]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(line)
        canvas.line(36, 30, document.pagesize[0] - 36, 30)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#617B8D"))
        canvas.drawString(
            36, 17,
            "ViajaYa | Uso administrativo | Informaci\u00f3n reservada"
        )
        canvas.drawRightString(
            document.pagesize[0] - 36,
            17,
            f"P\u00e1gina {document.page}"
        )
        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    return out.getvalue()


def generar(db: Connection, tipo: str, formato: str, desde: date, hasta: date,
            ruta: int | None = None, viaje: int | None = None, bus: int | None = None):
    """Coordina la consulta y generacion del reporte solicitado."""
    if desde > hasta or (hasta - desde).days >= MAX_DIAS:
        raise HTTPException(422, "Selecciona un período válido de hasta 366 días.")
    if tipo == "clientes" and any(x is not None for x in (ruta, viaje, bus)):
        raise HTTPException(422, "Clientes solo admite filtros de fecha.")
    rows = repo.consultar(db, tipo, desde, hasta, ruta, viaje, bus, MAX_FILAS + 1)
    if len(rows) > MAX_FILAS:
        raise HTTPException(
            422, "El reporte supera 5.000 registros. Reduce el período o los filtros."
        )
    periodo = f"{desde:%d/%m/%Y} - {hasta:%d/%m/%Y}"
    filtros = f"Ruta: {ruta or 'Todas'} | Viaje: {viaje or 'Todos'} | Bus: {bus or 'Todos'}"
    if tipo == "clientes":
        filtros = "Clientes registrados"
    generado = datetime.now(BOGOTA).strftime("%d/%m/%Y %H:%M")
    exporter = _pdf if formato == "pdf" else _excel
    return exporter(tipo, rows, periodo, filtros, generado)
