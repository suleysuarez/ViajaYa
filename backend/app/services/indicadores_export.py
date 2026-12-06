"""Generacion de exportaciones PDF y XLSX de indicadores administrativos."""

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


def _pdf(sections, metadata, data):
    from reportlab.graphics.shapes import (
        Circle,
        Drawing,
        Line,
        PolyLine,
        Rect,
        String,
    )
    from reportlab.platypus import KeepTogether, PageBreak, Table

    out = BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        leftMargin=34,
        rightMargin=34,
        topMargin=28,
        bottomMargin=35,
        title="ViajaYa - Indicadores administrativos",
    )

    styles = getSampleStyleSheet()
    blue = colors.HexColor("#173B5B")
    light = colors.HexColor("#EDF4F9")
    grid = colors.HexColor("#DCE5ED")
    palette = [
        colors.HexColor("#397DB4"),
        colors.HexColor("#C45B5B"),
        colors.HexColor("#27866A"),
    ]

    styles["Title"].textColor = blue
    styles["Heading2"].textColor = blue
    styles["Heading2"].keepWithNext = True
    styles["Normal"].fontSize = 9
    styles["Normal"].leading = 11

    story = []

    def heading(title):
        """Agrega un encabezado de seccion al documento PDF."""
        story.append(Paragraph(escape(title), styles["Heading2"]))
        story.append(Spacer(1, 5))

    def note(value):
        """Agrega una nota descriptiva al documento PDF."""
        story.append(Paragraph(escape(value), styles["Normal"]))
        story.append(Spacer(1, 8))

    def display(value):
        """Formatea valores para su representacion textual en el reporte."""
        if value is None:
            return "No disponible"
        if isinstance(value, bool):
            return "Si" if value else "No"
        if isinstance(value, (int, float)):
            return str(value)
        if hasattr(value, "quantize"):
            return f"{value:,.2f}"
        return str(value)

    def table(columns, rows, widths=None):
        """Agrega una tabla con encabezados repetibles o una nota sin registros."""
        if not rows:
            note("Sin registros disponibles.")
            return

        body = [[Paragraph(escape(str(c)), styles["Normal"]) for c in columns]]

        body.extend(
            [[Paragraph(escape(display(v)), styles["Normal"]) for v in row] for row in rows]
        )

        t = LongTable(
            body,
            colWidths=widths or [doc.width / len(columns)] * len(columns),
            repeatRows=1,
        )

        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), grid),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )

        story.extend([t, Spacer(1, 12)])

    def bars(title, items, unit=""):
        """Dibuja barras horizontales para un maximo de diez elementos."""
        heading(title)

        if not items:
            note("Sin registros disponibles.")
            return

        items = items[:10]
        width = doc.width - 15
        height = 30 + len(items) * 21
        drawing = Drawing(width, height)

        maximum = max(1, max(float(v) for _, v in items))

        for i, (label, value) in enumerate(items):
            y = height - 25 - i * 21
            n = float(value)

            drawing.add(
                String(
                    5,
                    y + 4,
                    str(label)[:48],
                    fontSize=9,
                    fillColor=blue,
                )
            )

            drawing.add(
                Rect(
                    235,
                    y,
                    width - 310,
                    12,
                    fillColor=light,
                    strokeColor=None,
                )
            )

            drawing.add(
                Rect(
                    235,
                    y,
                    max(0, n / maximum * (width - 310)),
                    12,
                    fillColor=palette[0],
                    strokeColor=None,
                )
            )

            drawing.add(
                String(
                    width - 5,
                    y + 3,
                    f"{n:,.2f}".rstrip("0").rstrip(".") + unit,
                    fontSize=9,
                    textAnchor="end",
                    fillColor=blue,
                )
            )

        story.extend([drawing, Spacer(1, 10)])

    def pareto_chart(routes):
        """Representa ventas por ruta y su porcentaje acumulado."""
        heading("Pareto de demanda por ruta")

        if not routes:
            note("Sin ventas disponibles.")
            return

        w = doc.width - 20
        drawing = Drawing(w, 205)

        left = 45
        right = w - 45
        bottom = 55
        top = 175

        maximum = max(1, max(r["vendidos"] for r in routes))
        step = (right - left) / len(routes)
        points = []

        for pct in (0, 25, 50, 75, 100):
            y = bottom + pct / 100 * (top - bottom)

            drawing.add(
                Line(
                    left,
                    y,
                    right,
                    y,
                    strokeColor=grid,
                )
            )

            drawing.add(
                String(
                    left - 7,
                    y - 3,
                    f"{maximum * pct / 100:.1f}",
                    fontSize=8,
                    textAnchor="end",
                    fillColor=blue,
                )
            )

            drawing.add(
                String(
                    right + 7,
                    y - 3,
                    f"{pct}%",
                    fontSize=8,
                    fillColor=palette[2],
                )
            )

        for i, route in enumerate(routes):
            x = left + step * (i + 0.5)
            value = float(route["vendidos"])
            height = value / maximum * (top - bottom)
            bar_width = min(45, step * 0.55)

            drawing.add(
                Rect(
                    x - bar_width / 2,
                    bottom,
                    bar_width,
                    height,
                    fillColor=palette[0],
                    strokeColor=None,
                )
            )

            drawing.add(
                String(
                    x,
                    bottom - 15,
                    str(i + 1),
                    fontSize=9,
                    textAnchor="middle",
                    fillColor=blue,
                )
            )

            pct = route.get("acumulado")

            if pct is not None:
                y = bottom + float(pct) / 100 * (top - bottom)
                points.extend([x, y])

        if len(points) >= 4:
            drawing.add(
                PolyLine(
                    points,
                    strokeColor=palette[2],
                    strokeWidth=2,
                )
            )

        for i in range(0, len(points), 2):
            drawing.add(
                Circle(
                    points[i],
                    points[i + 1],
                    3,
                    fillColor=palette[2],
                    strokeColor=None,
                )
            )

        drawing.add(
            String(
                left,
                192,
                "Tiquetes vendidos",
                fontSize=9,
                fillColor=palette[0],
            )
        )

        drawing.add(
            String(
                right,
                192,
                "Porcentaje acumulado",
                fontSize=9,
                textAnchor="end",
                fillColor=palette[2],
            )
        )

        story.extend([drawing, Spacer(1, 10)])

    def financial_chart():
        """Dibuja la evolucion de ventas brutas, reembolsos e ingresos netos."""
        heading("Evolucion financiera")

        rows = data.get("desglose_temporal", [])

        if not rows:
            note("Sin registros disponibles.")
            return

        keys = ["ventas_brutas", "reembolsos", "ingresos_netos"]
        labels = ["Ventas brutas", "Reembolsos", "Ingresos netos"]

        numbers = [float(r.get(key) or 0) for r in rows for key in keys]

        low = min(0, *numbers)
        high = max(0, *numbers)
        span = high - low or 1

        w = doc.width - 15
        drawing = Drawing(w, 205)

        left = 100
        right = w - 20
        bottom = 35
        top = 165

        def x(i):
            """Convierte el indice del periodo en una coordenada horizontal."""
            return left + i * (right - left) / max(1, len(rows) - 1)

        def y(v):
            """Convierte un importe en una coordenada vertical del grafico."""
            return bottom + (v - low) / span * (top - bottom)

        for i in range(5):
            value = low + span * i / 4
            pos = y(value)

            drawing.add(Line(left, pos, right, pos, strokeColor=grid))

            drawing.add(
                String(
                    left - 8,
                    pos - 3,
                    f"{value:,.0f}",
                    textAnchor="end",
                    fontSize=9,
                    fillColor=blue,
                )
            )

        for index, key in enumerate(keys):
            points = []

            for i, row in enumerate(rows):
                value = float(row.get(key) or 0)
                points.extend([x(i), y(value)])

            if len(rows) > 1:
                drawing.add(
                    PolyLine(
                        points,
                        strokeColor=palette[index],
                        strokeWidth=1.7,
                    )
                )
            else:
                drawing.add(
                    Circle(
                        points[0],
                        points[1],
                        3,
                        fillColor=palette[index],
                        strokeColor=None,
                    )
                )

            lx = 100 + index * 175
            drawing.add(
                Rect(
                    lx,
                    187,
                    10,
                    10,
                    fillColor=palette[index],
                    strokeColor=None,
                )
            )
            drawing.add(
                String(
                    lx + 15,
                    188,
                    labels[index],
                    fontSize=9,
                    fillColor=blue,
                )
            )

        indexes = sorted(
            {
                0,
                len(rows) - 1,
                *range(0, len(rows), max(1, len(rows) // 5)),
            }
        )

        for i in indexes:
            drawing.add(
                String(
                    x(i),
                    18,
                    str(rows[i]["periodo"]),
                    fontSize=8,
                    textAnchor="middle",
                    fillColor=blue,
                )
            )

        story.append(drawing)

    def boxplot(title, stats):
        """Dibuja un resumen de cinco numeros cuando la muestra es suficiente."""
        keys = ("minimo", "p25", "mediana", "p75", "maximo")

        if stats.get("muestra_insuficiente"):
            return

        if any(stats.get(k) is None for k in keys):
            return

        lo, q1, median, q3, hi = [float(stats[k]) for k in keys]

        w = doc.width - 20
        drawing = Drawing(w, 85)
        span = hi - lo

        def x(v):
            """Proyecta un valor estadistico sobre el eje horizontal."""
            if span == 0:
                return w / 2
            return 55 + (v - lo) / span * (w - 110)

        drawing.add(
            Line(
                x(lo),
                45,
                x(hi),
                45,
                strokeColor=blue,
            )
        )

        for value in (lo, hi):
            drawing.add(
                Line(
                    x(value),
                    32,
                    x(value),
                    58,
                    strokeColor=blue,
                )
            )

        drawing.add(
            Rect(
                x(q1),
                27,
                max(1, x(q3) - x(q1)),
                36,
                fillColor=light,
                strokeColor=blue,
            )
        )

        drawing.add(
            Line(
                x(median),
                27,
                x(median),
                63,
                strokeColor=palette[2],
                strokeWidth=2.5,
            )
        )

        for value in sorted(set((lo, hi))):
            drawing.add(
                String(
                    x(value),
                    12,
                    f"{value:,.2f}",
                    fontSize=9,
                    textAnchor="middle",
                    fillColor=blue,
                )
            )

        drawing.add(
            String(
                w / 2,
                73,
                f"Mediana: {median:,.2f}",
                fontSize=9,
                textAnchor="middle",
                fillColor=blue,
            )
        )

        story.append(
            KeepTogether(
                [
                    Paragraph(escape(title), styles["Heading2"]),
                    drawing,
                    Spacer(1, 8),
                ]
            )
        )

    # Page 1: executive summary
    story.append(Paragraph("ViajaYa | Indicadores administrativos", styles["Title"]))

    filtros = [
        Paragraph(
            escape(f"{key}: {value}"),
            styles["Normal"],
        )
        for key, value in metadata.items()
    ]

    while len(filtros) % 3:
        filtros.append("")

    story.append(
        Table(
            [filtros[i : i + 3] for i in range(0, len(filtros), 3)],
            colWidths=[doc.width / 3] * 3,
        )
    )

    story.append(Spacer(1, 10))

    heading("Resumen ejecutivo")

    metrics = [
        ("Ventas brutas (COP)", data.get("ventas_brutas")),
        ("Reembolsos (COP)", data.get("reembolsos")),
        ("Ingresos netos (COP)", data.get("ingresos_netos")),
        ("Tiquetes vendidos", data.get("tiquetes_vendidos")),
        ("Ticket promedio (COP)", data.get("ticket_promedio")),
        ("Conversion (%)", data.get("conversion_compras")),
        ("Ocupacion ponderada (%)", data.get("ocupacion_porcentaje")),
        ("Cancelaciones", data.get("cancelaciones")),
    ]

    cards = []

    for i in range(0, len(metrics), 4):
        cards.append(
            [
                Paragraph(
                    escape(label) + "<br/><b>" + escape(display(value)) + "</b>",
                    styles["Normal"],
                )
                for label, value in metrics[i : i + 4]
            ]
        )

    summary = Table(cards, colWidths=[doc.width / 4] * 4)
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), light),
                ("BOX", (0, 0), (-1, -1), 0.5, grid),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    story.append(summary)
    story.append(Spacer(1, 10))
    financial_chart()

    # Page 2: commercial analysis
    story.append(PageBreak())
    heading("Analisis comercial")

    routes = data.get("pareto_rutas", [])

    pareto_chart(routes)

    table(
        ["Ruta", "Tiquetes", "Acumulado (%)"],
        [
            [
                f"{r['origen']} - {r['destino']}",
                r["vendidos"],
                r.get("acumulado"),
            ]
            for r in routes
        ],
        [doc.width * 0.6, doc.width * 0.2, doc.width * 0.2],
    )

    bars("Embudo de pagos", [(r["etapa"], r["cantidad"]) for r in data.get("embudo_pagos", [])])

    bars(
        "Distribucion de reembolsos",
        [(r["tramo"], r["cantidad"]) for r in data.get("distribucion_reembolsos", [])],
    )

    # Statistical summary by group
    story.append(PageBreak())
    heading("Estadisticas y calidad de datos")

    groups = [
        ("Operacion", "operacion"),
        ("Ventas y pagos", "estadisticas_ventas"),
        ("Cancelaciones", "estadisticas_cancelaciones"),
        ("Clientes y fidelizacion", "estadisticas_clientes"),
        ("Asistente virtual", "estadisticas_asistente"),
        ("Calidad de datos", "calidad_datos"),
    ]

    for title, key in groups:
        heading(title)

        values = data.get(key)

        if not isinstance(values, dict):
            note("No disponible.")
            continue

        table(
            ["Indicador", "Valor"],
            [[_label(k), v] for k, v in values.items() if not isinstance(v, (dict, list))],
            [doc.width * 0.65, doc.width * 0.35],
        )

    # Descriptive statistics and histograms
    story.append(PageBreak())
    heading("Estadisticas descriptivas")

    for key, stats in data.get("estadisticas_descriptivas", {}).items():
        if not stats:
            continue

        heading(_label(key))

        if stats.get("muestra_insuficiente"):
            note("Muestra insuficiente: menos de cinco observaciones.")

        table(
            ["N", "Media", "Mediana", "Minimo", "Maximo", "P90"],
            [
                [
                    stats.get("n"),
                    stats.get("media"),
                    stats.get("mediana"),
                    stats.get("minimo"),
                    stats.get("maximo"),
                    stats.get("p90"),
                ]
            ],
        )

        if not stats.get("muestra_insuficiente"):
            bars(
                "Histograma",
                [
                    (
                        f"{float(r['desde']):.2f} - {float(r['hasta']):.2f}",
                        r["cantidad"],
                    )
                    for r in stats.get("histograma", [])
                ],
            )

    story.append(PageBreak())
    heading("Diagramas de caja")

    for key in ("valor_tiquete", "ocupacion_viaje"):
        stats = data.get("estadisticas_descriptivas", {}).get(key)

        if stats and not stats.get("muestra_insuficiente"):
            boxplot(_label(key), stats)
        else:
            note(_label(key) + ": muestra insuficiente o no disponible.")

    note(
        "Las cajas representan los cuartiles 25 y 75. "
        "La linea interior indica la mediana y los extremos "
        "representan el minimo y el maximo."
    )

    heading("Notas del informe")
    note(
        "Este PDF presenta un resumen administrativo. "
        "La exportacion Excel conserva todas las tablas y "
        "series temporales detalladas del periodo seleccionado. "
        "Las estadisticas del asistente y calidad de datos "
        "son globales."
    )

    def footer(canvas, document):
        """Agrega el pie de pagina del documento de indicadores."""
        canvas.saveState()
        canvas.setStrokeColor(grid)
        canvas.line(34, 29, document.pagesize[0] - 34, 29)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(blue)
        canvas.drawString(34, 16, "ViajaYa | Uso administrativo")
        canvas.drawRightString(
            document.pagesize[0] - 34,
            16,
            f"Pagina {document.page}",
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)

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
