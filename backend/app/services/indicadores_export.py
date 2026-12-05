from datetime import datetime, timedelta, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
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
    wb = Workbook()
    ws = wb.active
    ws.title = "Consulta"

    ws.append(["ViajaYa - Indicadores administrativos"])

    for key, value in metadata.items():
        ws.append([key, str(value)])

    ws.column_dimensions["A"].width = 45
    ws.column_dimensions["B"].width = 55
    ws["A1"].font = Font(bold=True, size=15, color=AZUL)

    for i, (title, columns, rows) in enumerate(sections, 1):
        safe_title = title.translate(str.maketrans({c: "-" for c in "/\\:*?[]"}))
        sheet = wb.create_sheet(f"{i:02d} {safe_title}"[:31])
        sheet.append(columns)

        for row in rows:
            sheet.append([_value(v) for v in row])

        for row in sheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    cell.data_type = "s"

        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor=AZUL)
            cell.alignment = Alignment(wrap_text=True)

        for column in sheet.columns:
            width = max(len(str(cell.value or "")) for cell in column)
            sheet.column_dimensions[column[0].column_letter].width = min(65, max(15, width + 3))

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    out = BytesIO()
    wb.save(out)

    return out.getvalue()


def _pdf(sections, metadata):
    out = BytesIO()

    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        leftMargin=30,
        rightMargin=30,
        topMargin=30,
        bottomMargin=35,
        title="ViajaYa - Indicadores administrativos",
    )

    styles = getSampleStyleSheet()

    story = [
        Paragraph("ViajaYa | Indicadores administrativos", styles["Title"]),
        Spacer(1, 12),
    ]

    for key, value in metadata.items():
        story.append(
            Paragraph(
                escape(f"{key}: {value}"),
                styles["Normal"],
            )
        )

    story.append(Spacer(1, 15))

    for title, columns, rows in sections:
        story.append(Paragraph(escape(title), styles["Heading2"]))

        if not rows:
            story.append(Paragraph("Sin registros", styles["Normal"]))
            continue

        data = [[Paragraph(escape(str(c)), styles["Normal"]) for c in columns]]

        for row in rows:
            data.append(
                [
                    Paragraph(
                        escape(str(_value(v))),
                        styles["Normal"],
                    )
                    for v in row
                ]
            )

        table = LongTable(
            data,
            colWidths=[doc.width / len(columns)] * len(columns),
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE8EF")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F1F5F8")],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )

        story.extend([table, Spacer(1, 15)])

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(30, 18, "ViajaYa | Uso administrativo")
        canvas.drawRightString(
            document.pagesize[0] - 30,
            18,
            f"Pagina {document.page}",
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)

    return out.getvalue()


def generar_indicadores(resultado, formato, filtros):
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

    return _pdf(sections, metadata)
