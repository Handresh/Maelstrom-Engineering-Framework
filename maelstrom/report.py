"""Generate an in-memory review copy from a calculated scenario."""

from datetime import datetime, timezone
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import __version__
from .gas import FIELDS, SCOPE


INK = colors.HexColor("#182620")
TEAL = colors.HexColor("#0c6454")
MUTED = colors.HexColor("#475a52")
LINE = colors.HexColor("#dbe5de")


def _number(value, places):
    return f"{value:,.{places}f}".replace(",", " ").replace(".", ",")


def _table(headers, rows, widths):
    cells = [headers, *rows]
    return Table(cells, colWidths=widths, repeatRows=1, style=TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
    ]))


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(20 * mm, 17 * mm, 190 * mm, 17 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(20 * mm, 12 * mm, "MAELSTROM ENGINEERING  /  Copia para revisión")
    canvas.drawRightString(190 * mm, 12 * mm, f"Página {doc.page}")
    canvas.restoreState()


def generate_pdf(result):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, title="Memoria de cálculo de cañerías de gas",
        author="Maelstrom Engineering Framework", leftMargin=20 * mm,
        rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=23 * mm,
    )
    heading = ParagraphStyle("Heading", fontName="Helvetica-Bold", fontSize=12,
                             leading=15, textColor=INK, spaceBefore=14, spaceAfter=6)
    title = ParagraphStyle("Title", fontName="Helvetica-Bold", fontSize=24,
                           leading=28, textColor=INK, spaceAfter=5)
    body = ParagraphStyle("Body", fontSize=9, leading=13, textColor=MUTED, spaceAfter=3)
    label = ParagraphStyle("Label", fontName="Helvetica-Bold", fontSize=9,
                           leading=13, textColor=TEAL, spaceAfter=7)
    metadata = ParagraphStyle("Metadata", parent=body, alignment=TA_RIGHT)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    data = result["inputs"]
    story = [
        Paragraph("MAELSTROM ENGINEERING  /  PROTOTIPO DOCUMENTAL", label),
        Paragraph("Memoria de cálculo de cañerías de gas", title),
        Paragraph("Demostración interna · Copia para revisión", body),
        Paragraph(f"{date} · Aplicación {__version__} · Modelo {result['model_version']}", metadata),
        Paragraph("Resultados por tramo", heading),
    ]
    principal, branch = result["principal"], result["branch"]
    metrics = (
        ("Presión de entrada (bar abs.)", "inlet_bar_abs", 4),
        ("Presión de salida (bar abs.)", "outlet_bar_abs", 4),
        ("Pérdida de presión (kPa)", "loss_kpa", 3),
        ("Caudal de referencia (m³/h)", "flow_m3_h", 1),
        ("Velocidad (m/s)", "velocity_ms", 2),
    )
    rows = [(label, _number(principal[key], places), _number(branch[key], places))
            for label, key, places in metrics]
    status = ["Bajo el umbral" if segment["below_threshold"] else "Revisar" for segment in (principal, branch)]
    rows.append(("Comparación con el umbral", *status))
    story.append(_table(("Variable", "Matriz", "Ramal"), rows, [82 * mm, 40 * mm, 40 * mm]))

    story.append(Paragraph("Datos de entrada", heading))
    rows = [(label, repr(data[key]).replace(".", ","), unit) for key, (label, unit) in FIELDS.items()]
    story.append(_table(("Parámetro", "Valor", "Unidad"), rows, [98 * mm, 39 * mm, 25 * mm]))
    story.extend([
        Paragraph("Método y alcance", heading),
        Paragraph(
            "El modelo calcula la presión inicial de la matriz y la presión final del ramal "
            "a partir de la presión en su conexión. Calcula el caudal de referencia y la "
            "velocidad con el diámetro interior y las propiedades del gas ingresadas.",
            body,
        ),
        Paragraph(
            f"Presión intermedia = {_number(result['intermediate_bar_abs'], 4)} bar abs. · "
            f"Factor de resistencia = {_number(result['resistance_factor'], 8)}.",
            body,
        ),
        Spacer(1, 2 * mm),
        *(Paragraph(note, body) for note in SCOPE),
    ])
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
