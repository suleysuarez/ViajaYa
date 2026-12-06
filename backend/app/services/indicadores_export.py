"""Generacion de exportaciones PDF y XLSX de indicadores administrativos."""

from datetime import datetime, timedelta, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import (
    CondPageBreak,
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

AZUL = "173B5B"


def _label(key):
    return key.replace("_", " ").capitalize()


def _sections(data):
    scalars = []
    tables = []

    def walk(obj, prefix=""):
        """Recorre los indicadores anidados y separa valores escalares y tablas."""
        for key, value in obj.items():
            name = prefix + _label(key)

            if isinstance(value, dict):
                walk(value, name + " / ")

            elif isinstance(value, list):
                if value and isinstance(value[0], dict):
                    columns = list(value[0])
                    tables.append(
                        (
                            name,
                            [_label(c) for c in columns],
                            [[row.get(c) for c in columns] for row in value],
                        )
                    )

            else:
                scalars.append([name, value])

    walk(data)

    return [
        ("Indicadores", ["Indicador", "Valor"], scalars),
        *tables,
    ]


def _value(value):
    if value is None:
        return "No disponible"

    if isinstance(value, bool):
        return "Si" if value else "No"

    return value




def _excel(sections, metadata):
    from numbers import Number
    from pathlib import Path

    from openpyxl.chart import BarChart, LineChart, Reference
    from openpyxl.drawing.image import Image as ExcelImage
    from openpyxl.styles import Border, Side
    from openpyxl.utils import get_column_letter

    navy = "102C45"
    blue = "41667E"
    sky = "85B4CE"
    light = "DCEBF2"
    stripe = "F1F4F6"

    groups = [
        "Resumen ejecutivo",
        "Ventas y pagos",
        "Operacion",
        "Cancelaciones",
        "Clientes",
        "Estadisticas",
        "Asistente virtual",
        "Alertas y calidad"
    ]

    wb = Workbook()
    wb.remove(wb.active)

    sheets = {}

    logo = (
        Path(__file__).resolve().parents[1]
        / "assets" / "reportes-logo.png"
    )

    def put(ws, row, col, value, bold=False,
            fill="FFFFFF", color=navy):

        cell = ws.cell(row, col)
        cell.value = _value(value)

        if isinstance(cell.value, str):
            cell.data_type = "s"

        numeric = isinstance(cell.value, Number)

        cell.font = Font(
            name="Calibri",
            size=10,
            bold=bold,
            color=(
                "BE1740"
                if numeric and cell.value < 0
                else color
            )
        )

        cell.fill = PatternFill(
            "solid", fgColor=fill
        )

        cell.alignment = Alignment(
            vertical="center",
            horizontal="right" if numeric else "left",
            wrap_text=True
        )

        cell.border = Border(
            bottom=Side(
                style="hair", color="DCE5EA"
            )
        )

        if numeric:
            cell.number_format = "#,##0.##"

        return cell

    def section(ws, row, title, columns=8):

        ws.merge_cells(
            start_row=row,
            start_column=1,
            end_row=row,
            end_column=columns
        )

        for j in range(1, columns + 1):
            ws.cell(row, j).fill = PatternFill(
                "solid", fgColor=light
            )

        cell = ws.cell(row, 1)
        cell.value = title.upper()
        cell.data_type = "s"

        cell.font = Font(
            name="Calibri",
            bold=True, size=11, color=navy
        )

        cell.alignment = Alignment(
            vertical="center", indent=1
        )

        ws.row_dimensions[row].height = 23

    for name in groups:

        ws = wb.create_sheet(name)
        sheets[name] = ws

        ws.sheet_view.showGridLines = False
        ws.sheet_view.zoomScale = 85
        ws.sheet_properties.tabColor = navy

        for j in range(1, 9):
            ws.column_dimensions[
                get_column_letter(j)
            ].width = 15

        ws.merge_cells("C1:H1")

        ws["C1"] = name.upper()

        ws["C1"].font = Font(
            name="Calibri",
            bold=True, size=17, color=navy
        )

        ws["C1"].alignment = Alignment(
            horizontal="right",
            vertical="center"
        )

        ws.row_dimensions[1].height = 39

        if logo.is_file():

            img = ExcelImage(str(logo))

            scale = min(
                105 / img.width,
                34 / img.height
            )

            img.width *= scale
            img.height *= scale

            ws.add_image(img, "A1")

        else:
            put(ws, 1, 1, "ViajaYa", True)

        for j in range(1, 9):
            ws.cell(1, j).border = Border(
                bottom=Side(
                    style="medium", color=navy
                )
            )

    summary = sheets["Resumen ejecutivo"]

    section(summary, 3, "Periodo y filtros")

    pos = 4

    for key, value in metadata.items():

        summary.merge_cells(
            start_row=pos,
            start_column=1,
            end_row=pos,
            end_column=3
        )

        summary.merge_cells(
            start_row=pos,
            start_column=4,
            end_row=pos,
            end_column=8
        )

        put(summary, pos, 1, key, True, stripe)
        put(summary, pos, 4, str(value))

        summary.row_dimensions[pos].height = 23

        pos += 1

    section(summary, pos + 1, "Indicadores principales")

    summary_end = pos + 3

    cursors = {name: 4 for name in groups}
    cursors["Resumen ejecutivo"] = summary_end

    def classify(title):

        name = title.lower()

        if "descriptivas" in name:
            return "Estadisticas"

        if "asistente" in name:
            return "Asistente virtual"

        if "cliente" in name or "fidelizacion" in name:
            return "Clientes"

        if "cancelacion" in name or "reembolso" in name:
            return "Cancelaciones"

        if "alerta" in name or "calidad" in name:
            return "Alertas y calidad"

        if any(x in name for x in [
            "operacion", "ocupacion",
            "demanda", "pareto", "viaje",
            "capacidad", "asiento"
        ]):
            return "Operacion"

        return "Ventas y pagos"

    scalar_rows = {}
    tables = []

    for title, columns, rows in sections:

        if title == "Indicadores":

            for label, value in rows:
                scalar_rows[label] = value

        else:
            tables.append((title, columns, rows))

    # Main executive metrics.

    metrics = [
        "Ventas brutas",
        "Ingresos netos",
        "Tiquetes vendidos",
        "Ocupacion porcentaje",
        "Cancelaciones",
        "Compras pagadas"
    ]

    for i, label in enumerate(metrics):

        row = summary_end + (i // 2) * 3
        col = 1 if i % 2 == 0 else 5

        summary.merge_cells(
            start_row=row,
            start_column=col,
            end_row=row,
            end_column=col + 3
        )

        put(summary, row, col, label, True, light)

        summary.merge_cells(
            start_row=row + 1,
            start_column=col,
            end_row=row + 1,
            end_column=col + 3
        )

        cell = put(
            summary,
            row + 1,
            col,
            scalar_rows.get(label),
            True,
            stripe
        )

        cell.font = Font(
            name="Calibri",
            size=18,
            bold=True,
            color=navy
        )

        if label in ["Ventas brutas", "Ingresos netos"]:
            cell.number_format = '"$" #,##0.00'

        summary.row_dimensions[row + 1].height = 30

    # Compact executive charts.

    chart_top = summary_end + 11

    section(summary, chart_top, "Graficas principales")

    # Store complete original tables in hidden sheets.
    # They remain available for inspection and charts.

    references = {}

    for i, (title, columns, rows) in enumerate(tables, 1):

        data_ws = wb.create_sheet(f"Fuente {i:02d}")

        data_ws.append(columns)

        for row in rows:
            data_ws.append([_value(v) for v in row])

            for cell in data_ws[data_ws.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"

        data_ws.sheet_state = "hidden"

        references[title.lower()] = (
            data_ws, columns, rows
        )

    def chart_for(ws, title, source_name, keys,
                  anchor, temporal=False):

        source = references.get(source_name.lower())

        if not source:
            return False

        data_ws, columns, rows = source

        if not rows:
            return False

        indices = [
            columns.index(key) + 1
            for key in keys
            if key in columns
        ]

        if not indices:
            return False

        chart = LineChart() if temporal else BarChart()

        if not temporal:
            chart.type = "bar"

        for col in indices:

            chart.add_data(
                Reference(
                    data_ws,
                    min_col=col,
                    min_row=1,
                    max_row=len(rows) + 1
                ),
                titles_from_data=True
            )

        chart.set_categories(
            Reference(
                data_ws,
                min_col=1,
                min_row=2,
                max_row=len(rows) + 1
            )
        )

        chart.title = title
        chart.width = 11
        chart.height = 6
        chart.visible_cells_only = False

        if len(indices) == 1:
            chart.legend = None
        else:
            chart.legend.position = "b"
            chart.legend.overlay = False

        for i, series in enumerate(chart.series):

            color = [navy, sky, blue][i % 3]

            series.graphicalProperties.solidFill = color
            series.graphicalProperties.line.solidFill = color

        ws.add_chart(chart, anchor)

        return True

    chart_for(
        summary,
        "Evolucion financiera",
        "Desglose temporal",
        ["Ventas brutas", "Ingresos netos"],
        f"A{chart_top + 2}",
        True
    )

    chart_for(
        summary,
        "Tiquetes vendidos",
        "Desglose temporal",
        ["Vendidos"],
        f"E{chart_top + 2}",
        True
    )

    chart_for(
        summary,
        "Embudo de pagos",
        "Embudo pagos",
        ["Cantidad"],
        f"A{chart_top + 16}"
    )

    chart_for(
        summary,
        "Ocupacion (%)",
        "Desglose temporal",
        ["Ocupacion porcentaje"],
        f"E{chart_top + 16}",
        True
    )

    # Every scalar remains available in its thematic sheet.

    scalar_groups = {name: [] for name in groups}

    for label, value in scalar_rows.items():
        scalar_groups[classify(label)].append(
            (label, value)
        )

    for name in groups[1:]:

        ws = sheets[name]

        section(ws, 3, "Indicadores")

        pos = 4

        for label, value in scalar_groups[name]:

            ws.merge_cells(
                start_row=pos,
                start_column=1,
                end_row=pos,
                end_column=6
            )

            ws.merge_cells(
                start_row=pos,
                start_column=7,
                end_row=pos,
                end_column=8
            )

            fill = stripe if pos % 2 == 0 else "FFFFFF"

            put(ws, pos, 1, label, False, fill)
            put(ws, pos, 7, value, True, fill)

            ws.row_dimensions[pos].height = 26

            pos += 1

        cursors[name] = pos + 2

    # Reuse the original data without changing its values.

    for title, columns, rows in tables:

        name = classify(title)
        ws = sheets[name]

        pos = cursors[name]
        n = len(columns)

        section(ws, pos, title, max(8, n))

        pos += 1

        for j, label in enumerate(columns, 1):

            cell = put(
                ws, pos, j, label,
                True, navy, "FFFFFF"
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

            letter = get_column_letter(j)

            ws.column_dimensions[letter].width = max(
                ws.column_dimensions[letter].width,
                min(25, max(15, len(label) + 3))
            )

        ws.row_dimensions[pos].height = 32

        pos += 1

        for row in rows:

            height = 22

            for j, value in enumerate(row, 1):

                put(
                    ws, pos, j, value,
                    False,
                    stripe if pos % 2 == 0
                    else "FFFFFF"
                )

                if len(str(value or "")) > 35:
                    height = max(height, 42)

            ws.row_dimensions[pos].height = height
            pos += 1

        # Only selected, meaningful charts.

        chart_specs = {
            "embudo pagos": [
                ("Embudo de pagos", ["Cantidad"])
            ],
            "distribucion reembolsos": [
                ("Cantidad por tramo", ["Cantidad"]),
                ("Monto por tramo", ["Monto"])
            ],
            "serie asistente": [
                ("Solicitudes y consultas", [
                    "Solicitudes", "Consultas"
                ]),
                ("Solicitudes rechazadas", ["Rechazadas"])
            ],
            "desglose temporal": [
                ("Evolucion financiera", [
                    "Ventas brutas",
                    "Reembolsos",
                    "Ingresos netos"
                ])
            ]
        }

        specs = chart_specs.get(title.lower(), [])

        if "histograma" in title.lower():
            specs = [
                ("Distribucion de frecuencias", ["Cantidad"])
            ]

        chart_count = 0

        for chart_title, keys in specs:

            col = "A" if chart_count % 2 == 0 else "E"
            row = pos + 2 + (chart_count // 2) * 14

            created = chart_for(
                ws, chart_title, title, keys,
                f"{col}{row}",
                "temporal" in title.lower()
                or title.lower() == "serie asistente"
            )

            if created:
                chart_count += 1

        if chart_count:
            pos += ((chart_count + 1) // 2) * 14 + 3

        cursors[name] = pos + 2

    wb.active = 0

    out = BytesIO()
    wb.save(out)

    return out.getvalue()


def _pdf_column_widths(columns, rows, width):
    from reportlab.pdfbase.pdfmetrics import stringWidth

    weights = []

    for index, column in enumerate(columns):
        header_width = stringWidth(
            str(column), "Helvetica-Bold", 8
        )

        content_width = max(
            (
                stringWidth(str(_value(row[index])), "Helvetica", 8.5)
                for row in rows
            ),
            default=0,
        )

        preferred = max(
            42,
            min(header_width + 10, 155),
            min(content_width + 10, 220),
        )

        weights.append(preferred)

    total = sum(weights)

    return [width * weight / total for weight in weights]


def _pdf_table_groups(columns, rows, limit=8):
    if len(columns) <= limit:
        yield columns, rows
        return

    for start in range(1, len(columns), limit - 1):
        indices = [0, *range(start, min(start + limit - 1, len(columns)))]

        yield (
            [columns[i] for i in indices],
            [[row[i] for i in indices] for row in rows],
        )


def _pdf(sections, metadata, data):
    from pathlib import Path

    from reportlab.lib.enums import TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Image, Table

    out = BytesIO()

    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        leftMargin=36,
        rightMargin=36,
        topMargin=30,
        bottomMargin=42,
        title="ViajaYa - Indicadores administrativos"
    )

    width = doc.width - 12

    navy = colors.HexColor("#102C45")
    line = colors.HexColor("#D1E1E8")
    stripe = colors.HexColor("#F1F4F6")

    body = ParagraphStyle(
        "Body",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=navy
    )

    head = ParagraphStyle(
        "Head",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        textColor=colors.white
    )

    right = ParagraphStyle(
        "Right",
        parent=body,
        alignment=TA_RIGHT
    )

    title_style = ParagraphStyle(
        "Title",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=24,
        alignment=TA_RIGHT
    )

    section_style = ParagraphStyle(
        "Section",
        parent=body,
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=False
    )

    logo = (
        Path(__file__).resolve().parents[1]
        / "assets" / "reportes-logo.png"
    )

    logo_cell = Paragraph("<b>ViajaYa</b>", body)

    if logo.is_file():
        img = Image(str(logo))
        scale = min(
            110 / img.imageWidth,
            42 / img.imageHeight
        )
        img.drawWidth = img.imageWidth * scale
        img.drawHeight = img.imageHeight * scale
        logo_cell = img

    header = Table(
        [[
            logo_cell,
            Paragraph(
                "INDICADORES ADMINISTRATIVOS",
                title_style
            )
        ]],
        colWidths=[width * .23, width * .77]
    )

    header.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), .8, line),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12)
    ]))

    story = [header, Spacer(1, 8)]

    for key, value in metadata.items():
        story.append(Paragraph(
            "<b>" + escape(str(key)) + ":</b> "
            + escape(str(value)),
            body
        ))

    story.append(Spacer(1, 8))

    from numbers import Number

    def display(value):
        value = _value(value)

        if hasattr(value, "quantize"):
            return f"{value:,.2f}"

        return str(value)

    for title, columns, rows in sections:

        if not rows:
            story.append(Paragraph(
                escape(title.upper()), section_style
            ))
            story.append(Paragraph(
                "Sin registros disponibles.", body
            ))
            continue

        groups = list(_pdf_table_groups(columns, rows))

        for index, (group_columns, group_rows) in enumerate(groups, 1):
            heading = title.upper()

            if len(groups) > 1:
                heading += f" ({index}/{len(groups)})"

            story.append(CondPageBreak(85))
            story.append(Paragraph(
                escape(heading), section_style
            ))

            data_rows = [[
                Paragraph(escape(str(c)), head)
                for c in group_columns
            ]]

            for row in group_rows:
                data_rows.append([
                    Paragraph(
                        escape(display(value)),
                        right if isinstance(value, Number)
                        and not isinstance(value, bool)
                        else body
                    )
                    for value in row
                ])

            table = LongTable(
                data_rows,
                colWidths=_pdf_column_widths(
                    group_columns, group_rows, width
                ),
                repeatRows=1,
                hAlign="CENTER"
            )

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                 [colors.white, stripe]),
                ("LINEBELOW", (0, 1), (-1, -1), .3, line),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3)
            ]))

            story.extend([table, Spacer(1, 6)])

    def footer(canvas, document):
        canvas.saveState()

        canvas.setStrokeColor(line)
        canvas.line(
            36, 30,
            document.pagesize[0] - 36, 30
        )

        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(navy)

        canvas.drawString(
            36, 17,
            "ViajaYa | Uso administrativo"
        )

        canvas.drawRightString(
            document.pagesize[0] - 36,
            17,
            f"Pagina {document.page}"
        )

        canvas.restoreState()

    doc.build(
        story,
        onFirstPage=footer,
        onLaterPages=footer
    )

    return out.getvalue()


def generar_indicadores(resultado, formato, filtros):
    """Genera una exportacion de indicadores con filtros y fecha local. Selecciona
    XLSX o PDF segun el formato recibido.
    """
    data = resultado.model_dump(mode="python")

    metadata = {
        **filtros,
        "Generado en Colombia": datetime.now(timezone(timedelta(hours=-5))).strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
    }

    sections = _sections(data)

    if formato == "xlsx":
        return _excel(sections, metadata)

    return _pdf(sections, metadata, data)
