"""Generación del comprobante PDF de los tiquetes pagados."""

import base64
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import portrait
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus import Image as ReportLabImage

NAVY = colors.HexColor("#0F2E4C")
BABY = colors.HexColor("#9CC6E0")
PLATINUM = colors.HexColor("#F1F3F4")
SCARLET = colors.HexColor("#E4002B")
GREEN = colors.HexColor("#176B45")
GREEN_BG = colors.HexColor("#EAF8F1")
GLASS_BG = colors.HexColor("#F5FAFD")
GLASS_EDGE = colors.HexColor("#D8EAF4")
GLASS_HIGHLIGHT = colors.HexColor("#FFFFFF")
TICKET_PAGE = (80 * mm, 120 * mm)
MUTED = colors.HexColor("#526474")

class GlassTable(Table):
    """Panel de cristal sutil: tinte frío, borde translúcido y reflejo superior."""

    def drawOn(self, canvas, x, y, _sW=0):
        width = self._width
        height = self._height
        canvas.saveState()
        canvas.setFillColor(GLASS_BG)
        canvas.setFillAlpha(0.82)
        canvas.setStrokeColor(GLASS_EDGE)
        canvas.setLineWidth(0.8)
        canvas.roundRect(x, y, width, height, 5, fill=1, stroke=1)
        canvas.setFillAlpha(0.34)
        canvas.setFillColor(GLASS_HIGHLIGHT)
        canvas.roundRect(x + 1, y + height - 4, width - 2, 3, 2, fill=1, stroke=0)
        canvas.setStrokeColor(GLASS_HIGHLIGHT)
        canvas.setLineWidth(0.7)
        canvas.line(x + 5, y + height - 1, x + width - 5, y + height - 1)
        canvas.setStrokeColor(SCARLET)
        canvas.setLineWidth(1.25)
        canvas.line(x + 5, y + height - 1, x + 14, y + height - 1)
        canvas.setFillAlpha(1)
        canvas.restoreState()
        super().drawOn(canvas, x, y, _sW)


BANK_LABELS = {
    "BANCOLOMBIA": "Bancolombia",
    "DAVIVIENDA": "Davivienda",
    "BANCO_BOGOTA": "Banco de Bogotá",
    "BBVA": "BBVA Colombia",
    "BANCO_CAJA_SOCIAL": "Banco Caja Social",
    "BANCO_POPULAR": "Banco Popular",
    "BANCO_OCCIDENTE": "Banco de Occidente",
    "SCOTIABANK_COLPATRIA": "Scotiabank Colpatria",
    "BANCO_AGRARIO": "Banco Agrario",
    "BANCO_AV_VILLAS": "Banco AV Villas",
    "NU": "Nu Colombia",
}


def _fecha(value) -> str:
    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if isinstance(value, (datetime, date)):
        if isinstance(value, datetime):
            return value.strftime("%d/%m/%Y · %H:%M")
        return value.strftime("%d/%m/%Y")
    return "—"


def _dinero(value) -> str:
    amount = Decimal(str(value or 0))
    return "$" + f"{amount:,.0f}".replace(",", ".")


def _styles():
    base = getSampleStyleSheet()
    return {
        "eyebrow": ParagraphStyle(
            "ReceiptEyebrow", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=7, leading=9, textColor=MUTED, spaceAfter=4,
        ),
        "route": ParagraphStyle(
            "ReceiptRoute", parent=base["Heading1"], fontName="Helvetica-Bold",
            fontSize=12, leading=14, textColor=NAVY,
        ),
        "label": ParagraphStyle(
            "ReceiptLabel", parent=base["Normal"], fontName="Helvetica",
            fontSize=7, leading=8.5, textColor=MUTED,
        ),
        "value": ParagraphStyle(
            "ReceiptValue", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8.5, leading=10.5, textColor=NAVY,
        ),
        "value_right": ParagraphStyle(
            "ReceiptValueRight", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=8.5, leading=10.5, textColor=NAVY, alignment=TA_RIGHT,
        ),
        "total_label": ParagraphStyle(
            "ReceiptTotalLabel", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=9, leading=11, textColor=NAVY,
        ),
        "total": ParagraphStyle(
            "ReceiptTotal", parent=base["Normal"], fontName="Helvetica-Bold",
            fontSize=12.5, leading=15, textColor=NAVY, alignment=TA_RIGHT,
        ),
        "small": ParagraphStyle(
            "ReceiptSmall", parent=base["Normal"], fontName="Helvetica",
            fontSize=6.2, leading=7.5, textColor=MUTED,
        ),
    }


def _marco(canvas, document) -> None:
    """Dibuja el borde fino y redondeado del tiquete compacto."""
    width, height = TICKET_PAGE
    canvas.saveState()
    canvas.setStrokeColor(BABY)
    canvas.setLineWidth(0.75)
    canvas.roundRect(3 * mm, 3 * mm, width - 6 * mm, height - 6 * mm, 3 * mm, stroke=1, fill=0)
    # Reflejos de cristal muy tenues en las esquinas, sin afectar la lectura.
    canvas.setFillColor(BABY)
    canvas.setFillAlpha(0.16)
    canvas.roundRect(width - 29 * mm, height - 35 * mm, 19 * mm, 22 * mm, 5 * mm, fill=1, stroke=0)
    canvas.setFillColor(SCARLET)
    canvas.setFillAlpha(0.055)
    canvas.roundRect(5 * mm, height - 24 * mm, 2 * mm, 14 * mm, 1, fill=1, stroke=0)
    canvas.setFillColor(BABY)
    canvas.setFillAlpha(0.07)
    canvas.circle(13 * mm, 22 * mm, 9 * mm, fill=1, stroke=0)
    canvas.restoreState()


def generar_comprobante(compra: dict) -> bytes:
    """Genera una página de comprobante por cada tiquete activo de la compra."""
    pagos = compra.get("pagos", [])
    pago = next((p for p in reversed(pagos) if p.get("estado") == "APROBADO"), None)
    if not pago:
        raise ValueError("La compra no tiene un pago aprobado.")

    tiquetes = [t for t in compra.get("tiquetes", []) if t.get("estado") == "ACTIVO"]
    if not tiquetes:
        raise ValueError("La compra no tiene tiquetes activos.")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=portrait(TICKET_PAGE),
        rightMargin=5 * mm,
        leftMargin=5 * mm,
        topMargin=5 * mm,
        bottomMargin=5 * mm,
        title=f"Comprobante ViajaYa CMP-{compra['id_compra']:06d}",
        author="ViajaYa",
    )
    styles = _styles()
    story = []

    for index, ticket in enumerate(tiquetes):
        if index:
            story.append(PageBreak())

        logo_path = Path(__file__).resolve().parents[2] / "assets" / "viajaya-logo-400.webp.b64"
        logo_data = base64.b64decode(logo_path.read_text(encoding="ascii"))
        logo = ReportLabImage(
            BytesIO(logo_data), width=27 * mm, height=11 * mm, kind="proportional"
        )
        paid = Paragraph(
            '<font color="#176B45"><b>✓  Pago aprobado</b></font>',
            ParagraphStyle(
                "PaidBadge", parent=styles["value"], backColor=GREEN_BG,
                borderColor=colors.HexColor("#BDE8CF"), borderWidth=0.7,
                borderPadding=3, borderRadius=8, alignment=TA_RIGHT,
            ),
        )
        header = Table([[logo, paid]], colWidths=[35 * mm, 35 * mm])
        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.8, colors.HexColor("#DCE7EE")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
        ]))
        story.extend([header, Spacer(1, 2.5 * mm)])

        reference = Paragraph(
            f'<font color="#526474"><b>REFERENCIA</b></font><br/>'
            f'<font color="#0F2E4C"><b>CMP-{compra["id_compra"]:06d}</b></font>',
            ParagraphStyle("Reference", parent=styles["value"], alignment=TA_RIGHT, leading=10),
        )
        title = Paragraph("COMPROBANTE DE PAGO", styles["eyebrow"])
        route = Paragraph(
            f'{escape(str(ticket.get("origen", "Origen")))} → '
            f'{escape(str(ticket.get("destino", "Destino")))}',
            styles["route"],
        )
        story.append(Table(
            [[route, reference]],
            colWidths=[47 * mm, 23 * mm],
            style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]),
        ))
        story.extend([title, Spacer(1, 2 * mm)])

        seat = ticket.get("numero_silla", ticket.get("id_silla", "—"))
        passenger_rows = [
            [
                Paragraph("Pasajero", styles["label"]),
                Paragraph("Número de silla", ParagraphStyle(
                    "SeatLabel", parent=styles["label"], alignment=TA_RIGHT
                )),
            ],
            [
                Paragraph(escape(str(ticket.get("nombre_pasajero", "—"))), styles["value"]),
                Paragraph(
                    f'Silla <font color="#E4002B"><b>{escape(str(seat))}</b></font>',
                    styles["value_right"],
                ),
            ],
            [
                Paragraph("Fecha del viaje", styles["label"]),
                Paragraph("Fecha de pago", ParagraphStyle(
                    "PayDateLabel", parent=styles["label"], alignment=TA_RIGHT
                )),
            ],
            [
                Paragraph(_fecha(ticket.get("salida")), styles["value"]),
                Paragraph(_fecha(pago.get("fecha")), styles["value_right"]),
            ],
        ]
        details = GlassTable(passenger_rows, colWidths=[35 * mm, 35 * mm])
        details.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 2.5 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2.5 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 1.1 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.1 * mm),
            ("LINEBELOW", (0, 1), (-1, 1), 0.5, colors.HexColor("#D4DEE5")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.extend([details, Spacer(1, 2.5 * mm)])

        method = str(pago.get("metodo", "—"))
        entity = pago.get("entidad")
        bank_label = BANK_LABELS.get(entity, entity) if entity else ""
        method_label = method + (f" · {bank_label}" if method == "PSE" and bank_label else "")
        payment_row = GlassTable([[
            Paragraph("Método de pago", styles["label"]),
            Paragraph(f"<b>{method_label}</b>", styles["value_right"]),
        ]], colWidths=[35 * mm, 35 * mm])
        payment_row.setStyle(TableStyle([
            ("LEFTPADDING", (0, 0), (-1, -1), 2.5 * mm),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2.5 * mm),
            ("TOPPADDING", (0, 0), (-1, -1), 1.8 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.8 * mm),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.extend([payment_row, Spacer(1, 2.5 * mm)])

        amount = ticket.get("valor", 0)
        totals = Table([
            [Paragraph("Subtotal (1 tiquete)", styles["label"]),
             Paragraph(_dinero(amount), styles["value_right"])],
            [Paragraph("Tarifa de servicio en línea", styles["label"]),
             Paragraph(_dinero(0), styles["value_right"])],
            [Paragraph("Total pagado", styles["total_label"]),
             Paragraph(_dinero(amount) + ' <font size="9">COP</font>', styles["total"])],
        ], colWidths=[34 * mm, 36 * mm], rowHeights=[5.5 * mm, 5.5 * mm, 11.5 * mm])
        totals.setStyle(TableStyle([
            ("LINEBELOW", (0, 1), (-1, 1), 0.8, colors.HexColor("#CAD7E0")),
            ("LINEABOVE", (0, 2), (-1, 2), 1.2, SCARLET),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 1.2 * mm),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2 * mm),
        ]))
        story.extend([
            totals,
            Spacer(1, 2.5 * mm),
            HRFlowable(width="100%", color=BABY, thickness=0.8),
        ])
        story.extend([
            Spacer(1, 1.2 * mm),
            Paragraph(
                f'Tiquete {index + 1} de {len(tiquetes)} · Código: '
                f'<b>{escape(str(ticket.get("codigo", "—")).strip())}</b>',
                styles["small"],
            ),
            Paragraph(
                "Conserva este comprobante y preséntalo al abordar. "
                "ViajaYa · Transporte intermunicipal.",
                styles["small"],
            ),
        ])

    document.build(story, onFirstPage=_marco, onLaterPages=_marco)
    return buffer.getvalue()
