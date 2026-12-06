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


def _excel(tipo, rows, periodo, filtros, generado):
    titulo, nota, columnas = REPORTES[tipo]
    wb = Workbook()
    ws = wb.active
    ws.title = "Datos"
    ws.append([col[1] for col in columnas])
    for cell in ws[1]:
        cell.fill = PatternFill("solid", fgColor=AZUL)
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(wrap_text=True)
    ws.row_dimensions[1].height = 30
    for i, row in enumerate(rows, 2):
        for j, (key, _, kind) in enumerate(columnas, 1):
            _celda(ws.cell(i, j), row[key], kind)
    for j, (key, label, kind) in enumerate(columnas, 1):
        width = max([len(label) + 3, 15] + [len(_texto(r[key], kind)) + 2 for r in rows])
        ws.column_dimensions[get_column_letter(j)].width = min(48, width)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    summary = wb.create_sheet("Resumen", 0)
    summary.append(["ViajaYa | " + titulo])
    summary["A1"].font = Font(color=AZUL, bold=True, size=15)
    for label, value in [
        ("Período", periodo), ("Filtros", filtros),
        ("Generado (Colombia)", generado), ("Criterio", nota),
    ]:
        summary.append([label, value])
    for label, value, kind in _resumen(tipo, rows):
        summary.append([label])
        _celda(summary.cell(summary.max_row, 2), value, kind)
    summary.column_dimensions["A"].width = 42
    summary.column_dimensions["B"].width = 72
    for row in summary.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="center", wrap_text=True)
    wb.active = 0
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def _pdf(tipo, rows, periodo, filtros, generado):
    titulo, nota, columnas = REPORTES[tipo]
    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=30, rightMargin=30,
                            topMargin=32, bottomMargin=36, title=f"ViajaYa | {titulo}")
    body = ParagraphStyle("Body", fontName="Helvetica", fontSize=8, leading=10,
                          textColor=colors.HexColor("#24364A"), wordWrap="CJK")
    head = ParagraphStyle("Head", parent=body, fontName="Helvetica-Bold", textColor=colors.white)
    title = ParagraphStyle("Title", parent=body, fontName="Helvetica-Bold", fontSize=22,
                           leading=26, textColor=colors.HexColor("#173B5B"))
    meta = ParagraphStyle("Meta", parent=body, fontSize=10, leading=14)
    logo = Path(__file__).resolve().parents[1] / "assets" / "reportes-logo.png"
    story = []
    if logo.is_file():
        img = Image(str(logo))
        scale = min(100 / img.imageWidth, 42 / img.imageHeight)
        img.drawWidth, img.drawHeight = img.imageWidth * scale, img.imageHeight * scale
        img.hAlign = "LEFT"
        story += [img, Spacer(1, 6)]
    story += [Paragraph("ViajaYa | " + escape(titulo), title), Spacer(1, 8),
              Paragraph(escape(f"Período: {periodo} | {filtros}"), meta),
              Paragraph(escape(f"Generado: {generado} | {nota}"), meta), Spacer(1, 8)]
    resumen = " | ".join(f"{label}: {_texto(value, kind)}"
                         for label, value, kind in _resumen(tipo, rows))
    story += [Paragraph(escape(resumen), meta), Spacer(1, 12)]
    if rows:
        data = [[Paragraph(escape(label), head) for _, label, _ in columnas]]
        data += [[Paragraph(escape(_texto(row[key], kind)), body)
                  for key, _, kind in columnas] for row in rows]
        weights = [2 if key in {"pasajero", "conductor", "correo"} else
                   1.5 if key in {"fecha", "concepto", "total", "valor"} else 1
                   for key, _, _ in columnas]
        table = LongTable(data, colWidths=[doc.width * w / sum(weights) for w in weights],
                          repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173B5B")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F8")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No existen registros para los filtros seleccionados.", meta))

    def footer(canvas, document):
        """Agrega el pie de pagina al reporte PDF."""
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#617B8D"))
        canvas.drawString(30, 20, "ViajaYa | Uso administrativo | Información reservada")
        canvas.drawRightString(document.pagesize[0] - 30, 20, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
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
