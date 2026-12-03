"""
PDF downloads for donors: a single donation receipt and a full donation statement.
Built with ReportLab, so no browser or external service is needed.
"""
from html import escape
from io import BytesIO

from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL = colors.HexColor("#0f766e")
LIGHT = colors.HexColor("#f0fdfa")
BORDER = colors.HexColor("#d1d5db")

_styles = getSampleStyleSheet()
H_NGO = ParagraphStyle("ngo", parent=_styles["Title"], textColor=TEAL, fontSize=20, leading=24,
                       alignment=0, spaceAfter=2)
SMALL = ParagraphStyle("small", parent=_styles["Normal"], fontSize=9, leading=12,
                       textColor=colors.HexColor("#4b5563"))
BODY = ParagraphStyle("body", parent=_styles["Normal"], fontSize=11, leading=15)
H2 = ParagraphStyle("h2", parent=_styles["Heading2"], textColor=TEAL, fontSize=14, spaceBefore=8)


def _money(value):
    return f"Rs. {value:,.2f}"


def _header(title, ref):
    head = Table(
        [[Paragraph(escape(settings.NGO_NAME), H_NGO), Paragraph(f"<b>{title}</b><br/>{ref}", BODY)],
         [Paragraph(f"{escape(settings.NGO_ADDRESS)}<br/>{escape(settings.NGO_EMAIL)}", SMALL), ""]],
        colWidths=[110 * mm, 64 * mm],
    )
    head.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, 1), 2, TEAL),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 8),
    ]))
    return head


def _key_value_table(rows):
    t = Table(rows, colWidths=[55 * mm, 119 * mm])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def _build(story):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title="Donation document",
                            author=settings.NGO_NAME)
    doc.build(story)
    return buffer.getvalue()


def _payment_mode(d):
    return "Online (Demo mode)" if d.razorpay_signature == "demo-mode" else "Online (Razorpay)"


def receipt_pdf(d):
    """One paid donation -> receipt PDF bytes."""
    campaign = d.campaign.title if d.campaign else "General fund"
    local_paid = timezone.localtime(d.paid_at) if d.paid_at else None
    story = [
        _header("DONATION RECEIPT", d.receipt_number),
        Spacer(1, 12),
        Paragraph(
            f"Received with thanks from <b>{escape(d.donor_name)}</b> a sum of "
            f"<b>{_money(d.amount)}</b> towards <b>{escape(campaign)}</b>.", BODY),
        Spacer(1, 10),
        _key_value_table([
            ["Receipt number", d.receipt_number],
            ["Date of payment", local_paid.strftime("%d %b %Y, %I:%M %p") if local_paid else "-"],
            ["Donor name", d.donor_name],
            ["Email", d.email],
            ["Phone", d.phone],
            ["Campaign", campaign],
            ["Payment mode", _payment_mode(d)],
            ["Transaction ID", d.razorpay_payment_id or "-"],
            ["Amount", _money(d.amount)],
        ]),
        Spacer(1, 16),
        Paragraph("This is a computer-generated receipt and does not need a signature. "
                  "Thank you for supporting our work.", SMALL),
    ]
    return _build(story)


def statement_pdf(user, donations):
    """All of a donor's donations -> statement PDF bytes."""
    paid = [d for d in donations if d.status == "paid"]
    total = sum((d.amount for d in paid), 0)
    name = user.get_full_name() or user.username
    story = [
        _header("DONATION STATEMENT", timezone.localtime().strftime("Generated %d %b %Y")),
        Spacer(1, 12),
        _key_value_table([
            ["Donor", name],
            ["Email", user.email or "-"],
            ["Member since", timezone.localtime(user.date_joined).strftime("%d %b %Y")],
            ["Successful donations", str(len(paid))],
            ["Total donated", _money(total)],
        ]),
        Paragraph("Donation history", H2),
    ]
    rows = [["Date", "Receipt", "Campaign", "Amount", "Status"]]
    for d in donations:
        rows.append([
            timezone.localtime(d.created_at).strftime("%d-%m-%Y"),
            d.receipt_number or "-",
            Paragraph(escape(d.campaign.title if d.campaign else "General fund"), SMALL),
            _money(d.amount),
            d.get_status_display().split(" (")[0],
        ])
    if len(rows) == 1:
        rows.append(["-", "-", "No donations yet", "-", "-"])
    t = Table(rows, colWidths=[24 * mm, 36 * mm, 58 * mm, 32 * mm, 24 * mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (3, 1), (3, -1), "RIGHT"),
    ]))
    story += [t, Spacer(1, 14),
              Paragraph("Only donations with status Paid are counted in the total.", SMALL)]
    return _build(story)
