"""The files to attach: the resume and the cover letter made for one job, as
PDF and as Word. One clean column with plain headings, because the software
that screens resumes reads that best."""
from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor, Cm
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor('#111827')
SOFT = colors.HexColor('#4B5563')
LINE = colors.HexColor('#1F3A5F')


def _esc(text):
    return str(text or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _contact(profile):
    links = profile.links or {}
    short = lambda url: url.replace('https://', '').replace('http://', '').replace('www.', '').rstrip('/')
    parts = [f'{profile.location} ({profile.timezone_label})' if profile.timezone_label else profile.location,
             profile.phone, profile.email]
    more = [short(links[k]) for k in ('github', 'linkedin', 'portfolio') if links.get(k)]
    return [p for p in parts if p], more


def _sections(profile, pack):
    """The resume as plain data, so PDF and Word say exactly the same."""
    skills_first = pack.get('skills_first') or []
    groups = []
    if skills_first:
        groups.append(('Most relevant', skills_first))
    for name, items in (profile.skills or {}).items():
        rest = [s for s in items if s not in skills_first]
        if rest:
            groups.append((name, rest))
    return {
        'name': profile.full_name.upper(),
        'headline': pack.get('headline') or profile.headline,
        'summary': pack.get('summary') or profile.summary,
        'skills': groups,
        'experience': pack.get('experience') or profile.experience,
        'education': profile.education or [],
        'certifications': profile.certifications or [],
        'languages': profile.languages or [],
        'awards': profile.awards or [],
    }


def resume_pdf(profile, pack):
    data = _sections(profile, pack)
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=17 * mm, rightMargin=17 * mm, topMargin=14 * mm,
                            bottomMargin=14 * mm, title=f'{profile.full_name} Resume', author=profile.full_name)
    name = ParagraphStyle('name', fontName='Helvetica-Bold', fontSize=19, leading=23, alignment=TA_CENTER, textColor=INK)
    head = ParagraphStyle('head', fontName='Helvetica', fontSize=10.5, leading=14, alignment=TA_CENTER, textColor=LINE)
    contact = ParagraphStyle('contact', fontName='Helvetica', fontSize=9, leading=12.5, alignment=TA_CENTER, textColor=SOFT)
    section = ParagraphStyle('section', fontName='Helvetica-Bold', fontSize=10.5, leading=13, textColor=LINE, spaceBefore=9, spaceAfter=1)
    body = ParagraphStyle('body', fontName='Helvetica', fontSize=9.6, leading=13.2, textColor=INK)
    bullet = ParagraphStyle('bullet', parent=body, leftIndent=11, bulletIndent=1, spaceAfter=1.5)
    role = ParagraphStyle('role', fontName='Helvetica-Bold', fontSize=9.8, leading=13, textColor=INK)
    date = ParagraphStyle('date', fontName='Helvetica', fontSize=9.2, leading=13, textColor=SOFT, alignment=2)

    def heading(text):
        return [Paragraph(text.upper(), section), HRFlowable(width='100%', thickness=0.8, color=LINE, spaceAfter=4)]

    lines, more = _contact(profile)
    story = [Paragraph(_esc(data['name']), name), Paragraph(_esc(data['headline']), head), Spacer(1, 2),
             Paragraph(_esc(' | '.join(lines)), contact)]
    if more:
        story.append(Paragraph(_esc(' | '.join(more)), contact))
    story += heading('Professional summary') + [Paragraph(_esc(data['summary']), body)]
    story += heading('Skills')
    for group, items in data['skills']:
        story.append(Paragraph(f'<b>{_esc(group)}:</b> {_esc(", ".join(items))}', body))
    story += heading('Work experience')
    width = doc.width
    for job in data['experience']:
        row = Table([[Paragraph(f"{_esc(job['title'])} | {_esc(job['company'])}", role),
                      Paragraph(_esc(f"{job['start']} - {job['end']}"), date)]],
                    colWidths=[width * 0.74, width * 0.26])
        row.setStyle(TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                                 ('TOPPADDING', (0, 0), (-1, -1), 3), ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
                                 ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
        story.append(row)
        for line in job.get('bullets') or []:
            story.append(Paragraph(_esc(line), bullet, bulletText='•'))
    story += heading('Education')
    for item in data['education']:
        story.append(Paragraph(f"<b>{_esc(item['title'])}</b> | {_esc(item['school'])} ({_esc(item['years'])})", body))
    if data['certifications']:
        story += heading('Certifications') + [Paragraph(_esc('; '.join(data['certifications'])), body)]
    if data['languages']:
        story += heading('Languages') + [Paragraph(_esc(' | '.join(data['languages'])), body)]
    if data['awards']:
        story += heading('Awards and volunteering')
        story += [Paragraph(_esc(a), bullet, bulletText='•') for a in data['awards']]
    doc.build(story)
    return buffer.getvalue()


def _docx_base():
    document = Document()
    for part in document.sections:
        part.left_margin = part.right_margin = Cm(1.8)
        part.top_margin = part.bottom_margin = Cm(1.5)
    style = document.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(10.5)
    style.paragraph_format.space_after = Pt(2)
    return document


def _docx_heading(document, text):
    para = document.add_paragraph()
    para.paragraph_format.space_before = Pt(9)
    run = para.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    return para


def resume_docx(profile, pack):
    data = _sections(profile, pack)
    document = _docx_base()
    top = document.add_paragraph()
    top.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = top.add_run(data['name'])
    run.bold = True
    run.font.size = Pt(18)
    line = document.add_paragraph(data['headline'])
    line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lines, more = _contact(profile)
    for text in (' | '.join(lines), ' | '.join(more)):
        if text:
            para = document.add_paragraph(text)
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.runs[0].font.size = Pt(9.5)
    _docx_heading(document, 'Professional summary')
    document.add_paragraph(data['summary'])
    _docx_heading(document, 'Skills')
    for group, items in data['skills']:
        para = document.add_paragraph()
        para.add_run(f'{group}: ').bold = True
        para.add_run(', '.join(items))
    _docx_heading(document, 'Work experience')
    for job in data['experience']:
        para = document.add_paragraph()
        para.paragraph_format.space_before = Pt(4)
        para.add_run(f"{job['title']} | {job['company']}").bold = True
        para.add_run(f"    {job['start']} - {job['end']}")
        for bullet in job.get('bullets') or []:
            document.add_paragraph(bullet, style='List Bullet')
    _docx_heading(document, 'Education')
    for item in data['education']:
        para = document.add_paragraph()
        para.add_run(item['title']).bold = True
        para.add_run(f" | {item['school']} ({item['years']})")
    if data['certifications']:
        _docx_heading(document, 'Certifications')
        document.add_paragraph('; '.join(data['certifications']))
    if data['languages']:
        _docx_heading(document, 'Languages')
        document.add_paragraph(' | '.join(data['languages']))
    if data['awards']:
        _docx_heading(document, 'Awards and volunteering')
        for award in data['awards']:
            document.add_paragraph(award, style='List Bullet')
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def letter_pdf(profile, pack, application):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=24 * mm, rightMargin=24 * mm, topMargin=22 * mm,
                            bottomMargin=20 * mm, title=f'{profile.full_name} Cover Letter', author=profile.full_name)
    name = ParagraphStyle('name', fontName='Helvetica-Bold', fontSize=16, leading=20, textColor=INK)
    contact = ParagraphStyle('contact', fontName='Helvetica', fontSize=9.5, leading=13, textColor=SOFT)
    body = ParagraphStyle('body', fontName='Helvetica', fontSize=10.8, leading=16, textColor=INK, spaceAfter=10)
    lines, _more = _contact(profile)
    from django.utils import timezone
    story = [Paragraph(_esc(profile.full_name), name), Paragraph(_esc(' | '.join(lines)), contact),
             HRFlowable(width='100%', thickness=0.8, color=LINE, spaceBefore=6, spaceAfter=14),
             Paragraph(_esc(timezone.localdate().strftime('%d %B %Y')), contact), Spacer(1, 10)]
    for block in (pack.get('cover_letter') or '').split('\n\n'):
        if block.strip():
            story.append(Paragraph(_esc(block.strip()).replace('\n', '<br/>'), body))
    doc.build(story)
    return buffer.getvalue()


def answers_pdf(profile, pack, application):
    """The form answers on paper, to keep open beside the form."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title=f'{profile.full_name} Form Answers', author=profile.full_name)
    title = ParagraphStyle('title', fontName='Helvetica-Bold', fontSize=15, leading=19, textColor=INK)
    sub = ParagraphStyle('sub', fontName='Helvetica', fontSize=9.5, leading=13, textColor=SOFT)
    question = ParagraphStyle('q', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=LINE, spaceBefore=10)
    answer = ParagraphStyle('a', fontName='Helvetica', fontSize=10.2, leading=14.5, textColor=INK, spaceAfter=2)
    story = [Paragraph(_esc(f'Form answers: {application.title}'), title),
             Paragraph(_esc(f'{application.company}. Fix anything in [square brackets] before you paste it.'), sub),
             HRFlowable(width='100%', thickness=0.8, color=LINE, spaceBefore=6, spaceAfter=4)]
    for item in pack.get('answers') or []:
        story.append(Paragraph(_esc(item.get('q', '')), question))
        story.append(Paragraph(_esc(item.get('a', '')).replace('\n', '<br/>'), answer))
    doc.build(story)
    return buffer.getvalue()


def letter_docx(profile, pack, application):
    document = _docx_base()
    document.styles['Normal'].font.size = Pt(11)
    top = document.add_paragraph()
    run = top.add_run(profile.full_name)
    run.bold = True
    run.font.size = Pt(15)
    lines, _more = _contact(profile)
    document.add_paragraph(' | '.join(lines))
    document.add_paragraph('')
    for block in (pack.get('cover_letter') or '').split('\n\n'):
        if block.strip():
            para = document.add_paragraph(block.strip())
            para.paragraph_format.space_after = Pt(9)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()
