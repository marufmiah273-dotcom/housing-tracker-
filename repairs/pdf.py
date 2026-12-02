from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TEAL = colors.HexColor('#1d5c63')
INK = colors.HexColor('#0f1c26')
MUTED = colors.HexColor('#5b6770')
LINE = colors.HexColor('#d3dad9')


def build_case_pdf(case, logs):
    """Return the bytes of a one-case PDF report.

    case: a Case object. logs: a list of AuditLog objects, oldest first.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title=f'Case #{case.id}',
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    base = getSampleStyleSheet()
    title = ParagraphStyle('t', parent=base['Title'], textColor=INK, alignment=0, fontSize=20, spaceAfter=2)
    small = ParagraphStyle('s', parent=base['Normal'], textColor=MUTED, fontSize=9)
    h2 = ParagraphStyle('h2', parent=base['Heading2'], textColor=TEAL, fontSize=12, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle('b', parent=base['Normal'], fontSize=10, leading=14, textColor=INK)

    report = case.report
    contractor = case.contractor.username if case.contractor else 'Not assigned'
    tenant = report.tenant.username if report.tenant else '-'
    if case.deadline_at is not None and case.deadline_unit == 'hours':
        deadline = timezone.localtime(case.deadline_at).strftime('%d %b %Y, %H:%M')
    elif case.deadline:
        deadline = case.deadline.strftime('%d %b %Y')
    else:
        deadline = '-'

    story = [
        Paragraph('Repair Compliance Tracker', small),
        Paragraph(f'Case report #{case.id}', title),
        Paragraph(f'Generated {timezone.now().strftime("%d %b %Y, %H:%M")} UTC', small),
        Spacer(1, 10),
    ]

    rows = [
        ['Case', f'#{case.id}'],
        ['Urgency', report.severity.capitalize()],
        ['Status', case.get_status_display()],
        ['Deadline', deadline],
        ['Tenant', tenant],
        ['Contractor', contractor],
        ['Reported on', report.created_at.strftime('%d %b %Y')],
    ]
    details = Table(rows, colWidths=[35 * mm, 125 * mm])
    details.setStyle(TableStyle([
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('TEXTCOLOR', (0, 0), (0, -1), MUTED),
        ('TEXTCOLOR', (1, 0), (1, -1), INK),
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, LINE),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story += [details, Paragraph('Problem', h2), Paragraph(escape(report.description).replace('\n', '<br/>'), body)]

    story.append(Paragraph('History (audit log)', h2))
    data = [['When', 'Who', 'Action']]
    for log in logs:
        who = log.user.username if log.user else 'Deleted user'
        data.append([
            log.timestamp.strftime('%d %b %Y, %H:%M'),
            Paragraph(escape(who), body),
            Paragraph(escape(log.action), body),
        ])
    if len(data) == 1:
        data.append(['-', '-', 'No entries'])
    history = Table(data, colWidths=[38 * mm, 32 * mm, 90 * mm], repeatRows=1)
    history.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LINEBELOW', (0, 1), (-1, -1), 0.5, LINE),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(history)

    doc.build(story)
    return buffer.getvalue()