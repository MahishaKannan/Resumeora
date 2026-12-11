"""
PDF download (Phase 6), built with ReportLab.

The PDF follows the selected template as closely as PDF allows:
- Classic ATS: one column, black text, ruled headings (ATS-friendly).
- Modern Professional: violet header band, accent headings, violet dates.
- Minimal Elegant: serif text, centred name, section labels in a left column.
- Creative Professional: violet sidebar (contact, links, skills,
  certificates) next to the main column on the first page.
- Executive Timeline: split header, tinted summary box, skills grid and
  a timeline with dates in a left gutter.

Colour themes change the colours only. One-page fit: one_page_scale()
finds the largest text scale (down to 80%) that fits one A4 page; the
Word file and the preview use the same scale.

It reads the same checked structure as the preview (utils/resume_view.py),
so the content and the clickable links are the same. Long resumes flow
onto more pages; entry titles are kept with their first lines.

Fonts: the Bitstream Vera fonts that ship inside ReportLab are used for
sans-serif text, and Times for the Minimal Elegant serif text. Text in
scripts these fonts don't cover (for example Tamil or Hindi) may not
display in the PDF; the Word download shows it correctly.
"""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    FrameBreak,
    HRFlowable,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from services.resume_templates import TEMPLATES, get_template_spec
from utils.profile_model import DEFAULT_TEMPLATE, DEFAULT_THEME
from utils.resume_view import build_view

PAGE_WIDTH, PAGE_HEIGHT = A4
MARGIN = 16 * mm

_FONTS_READY = False


def _register_fonts() -> None:
    """Register the Vera fonts that are included with ReportLab (once)."""
    global _FONTS_READY
    if _FONTS_READY:
        return
    folder = Path(reportlab.__file__).parent / "fonts"
    for name, file in [("RzSans", "Vera.ttf"), ("RzSans-Bold", "VeraBd.ttf"),
                       ("RzSans-Italic", "VeraIt.ttf"), ("RzSans-BoldItalic", "VeraBI.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(folder / file)))
    pdfmetrics.registerFontFamily("RzSans", normal="RzSans", bold="RzSans-Bold",
                                  italic="RzSans-Italic", boldItalic="RzSans-BoldItalic")
    _FONTS_READY = True


def _x(text: str) -> str:
    """Escape text for a ReportLab paragraph."""
    return _xml_escape(str(text))


def _link(href: str, text: str, colour: str) -> str:
    """A clickable link inside a paragraph."""
    return f'<a href="{_x(href)}" color="{colour}"><u>{_x(text)}</u></a>'


def _fits_latin(text: str) -> bool:
    try:
        str(text).encode("cp1252")
        return True
    except UnicodeEncodeError:
        return False


class _Styles:
    """Paragraph styles for one template."""

    def __init__(self, spec: dict, base_size: float = 9.6):
        scale = spec.get("scale", 1.0)
        base_size = base_size * scale
        self.scale = scale
        serif = spec["pdf_font"] == "serif"
        self.serif = serif
        self.regular = "Times-Roman" if serif else "RzSans"
        self.bold = "Times-Bold" if serif else "RzSans-Bold"
        self.italic = "Times-Italic" if serif else "RzSans-Italic"
        self.text = spec["text"]
        self.muted = spec["muted"]
        self.accent = spec["accent"]
        self.heading_colour = spec["heading"]
        size = base_size + (0.8 if serif else 0)
        self.size = size
        self.body = ParagraphStyle("body", fontName=self.regular, fontSize=size, leading=size * 1.38,
                                   textColor=colors.HexColor(self.text), spaceAfter=2)
        self.bullet = ParagraphStyle("bullet", parent=self.body, leftIndent=11, bulletIndent=2,
                                     spaceAfter=1.5)
        self.sub = ParagraphStyle("sub", parent=self.body, fontSize=size - 0.6,
                                  textColor=colors.HexColor(self.muted),
                                  fontName=self.italic if serif else self.regular)
        self.title = ParagraphStyle("title", parent=self.body, fontName=self.bold, fontSize=size + 0.8)
        self.date = ParagraphStyle("date", parent=self.sub, alignment=TA_RIGHT)
        self.heading = ParagraphStyle("heading", parent=self.body, fontName=self.bold, fontSize=size,
                                      textColor=colors.HexColor(self.heading_colour), spaceBefore=9,
                                      spaceAfter=4, keepWithNext=1)
        self.name = ParagraphStyle("name", parent=self.body, fontName=self.bold, fontSize=22 * scale,
                                   leading=26 * scale, textColor=colors.HexColor(self.heading_colour))
        self.role = ParagraphStyle("role", parent=self.body, fontSize=size + 1.6, leading=(size + 1.6) * 1.3,
                                   textColor=colors.HexColor(self.accent if not serif else self.muted))
        self.contact = ParagraphStyle("contact", parent=self.body, fontSize=size - 0.8,
                                      textColor=colors.HexColor(self.muted))

    def safe(self, style: ParagraphStyle, text: str) -> ParagraphStyle:
        """Times only covers Western European letters; use Vera for anything else."""
        if self.serif and not _fits_latin(text):
            return ParagraphStyle(style.name + "-u", parent=style, fontName="RzSans")
        return style


def _p(styles: _Styles, style: ParagraphStyle, markup: str, plain: str = "") -> Paragraph:
    return Paragraph(markup, styles.safe(style, plain or markup))


def _head_row(styles, title, right, width):
    """Entry title on the left and a date on the right."""
    left = _p(styles, styles.title, _x(title), title)
    if not right:
        return left
    table = Table([[left, _p(styles, styles.date, right)]], colWidths=[width * 0.66, width * 0.34])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return table


def _bullets(styles, bullets):
    return [_p(styles, styles.bullet, _x(b), b) for b in bullets] if bullets else []


def _bullets_with_symbol(styles, bullets):
    return [Paragraph(_x(b), styles.safe(styles.bullet, b), bulletText="•") for b in bullets]


def _section_entries(view, styles, width, link_colour, skip=()):
    """Return [(section title, [entry flowable lists])] in resume order."""
    sections = []
    if view["summary"] and "Professional Summary" not in skip:
        sections.append(("Professional Summary", [[_p(styles, styles.body, _x(view["summary"]), view["summary"])]]))
    if "Education" not in skip:
        sections.append(("Education", [[_head_row(styles, view["degree"], _x(view["education_meta"]), width),
                                        _p(styles, styles.sub, _x(view["college"]), view["college"])]]))
    if "Skills" not in skip:
        rows = [_p(styles, styles.body, f"<b>Technical:</b> {_x(', '.join(view['technical_skills']))}",
                   ", ".join(view["technical_skills"]))]
        if view["soft_skills"]:
            rows.append(_p(styles, styles.body, f"<b>Soft skills:</b> {_x(', '.join(view['soft_skills']))}",
                           ", ".join(view["soft_skills"])))
        sections.append(("Skills", [rows]))
    if view["projects"] and "Projects" not in skip:
        entries = []
        for project in view["projects"]:
            links = " · ".join(_link(link["href"], link["label"], link_colour) for link in project["links"])
            entry = [_head_row(styles, project["name"], links, width)]
            if project["technologies"]:
                entry.append(_p(styles, styles.sub, _x(project["technologies"]), project["technologies"]))
            entry += _bullets_with_symbol(styles, project["bullets"])
            entries.append(entry)
        sections.append(("Projects", entries))
    if view["experience"] and "Experience" not in skip:
        entries = []
        for job in view["experience"]:
            entry = [_head_row(styles, job["role"], _x(job["duration"]), width),
                     _p(styles, styles.sub, _x(job["company"]), job["company"])]
            entry += _bullets_with_symbol(styles, job["bullets"])
            entries.append(entry)
        sections.append(("Experience", entries))
    if view["certificates"] and "Certifications" not in skip:
        sections.append(("Certifications", [[_certificate(styles, cert, link_colour)]
                                            for cert in view["certificates"]]))
    if view["research"] and "Research" not in skip:
        entries = []
        for paper in view["research"]:
            entry = [_head_row(styles, paper["title"], _x(paper["meta"]), width)]
            if paper["summary"]:
                entry.append(_p(styles, styles.body, _x(paper["summary"]), paper["summary"]))
            if paper["href"]:
                entry.append(_p(styles, styles.body, _link(paper["href"], "Read paper", link_colour)))
            entries.append(entry)
        sections.append(("Research", entries))
    return sections


def _certificate(styles, cert, link_colour, style=None):
    text = f"<b>{_x(cert['name'])}</b>"
    if cert["meta"]:
        text += f" · {_x(cert['meta'])}"
    if cert["href"]:
        text += " · " + _link(cert["href"], "View certificate", link_colour)
    return _p(styles, style or styles.body, text, cert["name"] + cert["meta"])


def _contact_markup(view, link_colour):
    return " · ".join(_link(c["href"], c["text"], link_colour) if c["href"] else _x(c["text"])
                      for c in view["contacts"])


def _contact_plain(view):
    return " ".join(c["text"] for c in view["contacts"])


# ---------- Layouts ----------

def _classic(view, spec):
    s = _Styles(spec)
    width = PAGE_WIDTH - 2 * MARGIN
    centre = lambda st: ParagraphStyle(st.name + "-c", parent=st, alignment=TA_CENTER)  # noqa: E731
    story = [_p(s, centre(s.name), _x(view["name"]), view["name"]),
             _p(s, centre(ParagraphStyle("r", parent=s.role, textColor=colors.HexColor(spec["heading"]))),
                _x(view["target_role"]), view["target_role"])]
    if view["headline"]:
        story.append(_p(s, centre(s.sub), _x(view["headline"]), view["headline"]))
    story.append(_p(s, centre(s.contact), _contact_markup(view, spec["link"]), _contact_plain(view)))
    for title, entries in _section_entries(view, s, width, spec["link"]):
        story.append(Paragraph(title.upper(), s.heading))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor(spec["heading"]),
                                spaceBefore=0, spaceAfter=5))
        story += [KeepTogether(entry + [Spacer(1, 4)]) for entry in entries]
    return story


def _modern(view, spec):
    s = _Styles(spec)
    width = PAGE_WIDTH - 2 * MARGIN
    white = ParagraphStyle("w", parent=s.name, textColor=colors.white)
    lilac = ParagraphStyle("l", parent=s.role, textColor=colors.HexColor(spec["soft"]))
    light = ParagraphStyle("c", parent=s.contact, textColor=colors.HexColor("#EDE9FE"))
    band = [_p(s, white, _x(view["name"]), view["name"]), _p(s, lilac, _x(view["target_role"]), view["target_role"])]
    if view["headline"]:
        band.append(_p(s, ParagraphStyle("h", parent=light, fontName="RzSans-Italic"),
                       _x(view["headline"]), view["headline"]))
    band.append(_p(s, light, _contact_markup(view, "#FFFFFF"), _contact_plain(view)))
    header = Table([[band]], colWidths=[width])
    header.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(spec["band"])),
                                ("LEFTPADDING", (0, 0), (-1, -1), 16), ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                                ("TOPPADDING", (0, 0), (-1, -1), 14), ("BOTTOMPADDING", (0, 0), (-1, -1), 14)]))
    story = [header, Spacer(1, 6)]
    s.date = ParagraphStyle("d", parent=s.date, textColor=colors.HexColor(spec["accent"]), fontName="RzSans-Bold")
    for title, entries in _section_entries(view, s, width, spec["link"]):
        heading = Table([["", Paragraph(title.upper(), ParagraphStyle("hh", parent=s.heading, spaceBefore=0,
                                                                    spaceAfter=0))]],
                        colWidths=[3, width - 3])
        heading.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, 0), colors.HexColor(spec["accent"])),
                                     ("LEFTPADDING", (1, 0), (1, 0), 7), ("TOPPADDING", (0, 0), (-1, -1), 1),
                                     ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        story += [Spacer(1, 7), heading, Spacer(1, 4)]
        story[-2].keepWithNext = True
        story += [KeepTogether(entry + [Spacer(1, 4)]) for entry in entries]
    return story


def _minimal(view, spec):
    s = _Styles(spec)
    width = PAGE_WIDTH - 2 * MARGIN
    label_w = 34 * mm
    centre = lambda st: ParagraphStyle(st.name + "-c", parent=st, alignment=TA_CENTER)  # noqa: E731
    role = ParagraphStyle("role-m", parent=s.role, fontSize=10.5 * s.scale, textColor=colors.HexColor(spec["accent"]))
    story = [_p(s, centre(ParagraphStyle("n", parent=s.name, fontName="Times-Roman", fontSize=26 * s.scale,
                                              leading=30 * s.scale, textColor=colors.HexColor(spec["heading"]))),
                _x(view["name"]), view["name"]),
             _p(s, centre(role), _x(view["target_role"]), view["target_role"])]
    if view["headline"]:
        story.append(_p(s, centre(s.sub), _x(view["headline"]), view["headline"]))
    story.append(_p(s, centre(s.contact), _contact_markup(view, spec["link"]), _contact_plain(view)))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#D9D2DD"), spaceBefore=8, spaceAfter=4))
    label_style = ParagraphStyle("lab", parent=s.body, fontName="Times-Roman", fontSize=8 * s.scale,
                                 textColor=colors.HexColor(spec["accent"]))
    for title, entries in _section_entries(view, s, width - label_w, spec["link"]):
        rows = [[Paragraph(title.upper(), label_style) if i == 0 else "",
                 entry] for i, entry in enumerate(entries)]
        table = Table(rows, colWidths=[label_w, width - label_w])
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 3),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story += [table, HRFlowable(width="100%", thickness=0.4, color=colors.HexColor("#EEE9F0"),
                                    spaceBefore=4, spaceAfter=4)]
    return story


def _creative(view, spec):
    s = _Styles(spec)
    side_w = PAGE_WIDTH * 0.34
    main_w = PAGE_WIDTH - side_w - 2 * 12 * mm
    white = colors.HexColor("#F5F3FF")
    sname = ParagraphStyle("sn", parent=s.name, textColor=colors.white, fontSize=20 * s.scale, leading=24 * s.scale)
    srole = ParagraphStyle("sr", parent=s.role, textColor=colors.HexColor(spec["soft"]))
    stext = ParagraphStyle("st", parent=s.body, textColor=white, fontSize=8.6 * s.scale, leading=12 * s.scale)
    shead = ParagraphStyle("sh", parent=s.heading, textColor=colors.HexColor(spec["soft"]), fontSize=8.8 * s.scale)
    side = [_p(s, sname, _x(view["name"]), view["name"]), _p(s, srole, _x(view["target_role"]), view["target_role"])]
    if view["headline"]:
        side.append(_p(s, ParagraphStyle("si", parent=stext, fontName="RzSans-Italic"),
                       _x(view["headline"]), view["headline"]))
    side.append(Paragraph("CONTACT", shead))
    for c in view["contacts"]:
        side.append(_p(s, stext, _link(c["href"], c["text"], "#FFFFFF") if c["href"] else _x(c["text"]), c["text"]))
    side.append(Paragraph("SKILLS", shead))
    side.append(_p(s, stext, _x(" · ".join(view["technical_skills"])), " ".join(view["technical_skills"])))
    if view["soft_skills"]:
        side.append(_p(s, stext, _x(" · ".join(view["soft_skills"])), " ".join(view["soft_skills"])))
    if view["certificates"]:
        side.append(Paragraph("CERTIFICATIONS", shead))
        side += [_certificate(s, cert, "#FFFFFF", stext) for cert in view["certificates"]]

    s.date = ParagraphStyle("d", parent=s.date, textColor=colors.HexColor(spec["accent"]), fontName="RzSans-Bold")
    main = [NextPageTemplate("later")]
    for i, (title, entries) in enumerate(_section_entries(view, s, main_w, spec["link"],
                                                           skip=("Skills", "Certifications"))):
        heading = Paragraph(f'<font color="{spec["accent"]}">—</font>  {title.upper()}',
                            ParagraphStyle("mh", parent=s.heading, spaceBefore=0 if i == 0 else 9))
        main += [heading] + [KeepTogether(entry + [Spacer(1, 4)]) for entry in entries]
    return side, main, side_w


def _timeline(view, spec):
    s = _Styles(spec)
    width = PAGE_WIDTH - 2 * MARGIN
    gutter = 27 * mm
    accent = colors.HexColor(spec["accent"])
    right = ParagraphStyle("tr", parent=s.contact, alignment=TA_RIGHT)
    left = [_p(s, s.name, _x(view["name"]), view["name"]), _p(s, s.role, _x(view["target_role"]), view["target_role"])]
    if view["headline"]:
        left.append(_p(s, s.sub, _x(view["headline"]), view["headline"]))
    contacts = [_p(s, right, _link(c["href"], c["text"], spec["link"]) if c["href"] else _x(c["text"]), c["text"])
                for c in view["contacts"]]
    header = Table([[left, contacts]], colWidths=[width * 0.6, width * 0.4])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                                ("LINEBELOW", (0, 0), (-1, 0), 2.5, accent)]))
    story = [header, Spacer(1, 8)]
    if view["summary"]:
        box = Table([[_p(s, s.body, _x(view["summary"]), view["summary"])]], colWidths=[width])
        box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(spec["tint"])),
                                 ("LINEBEFORE", (0, 0), (0, -1), 3, accent),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                                 ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        story.append(box)

    def heading(title):
        return Paragraph(title.upper(), s.heading)

    skills = view["technical_skills"] + view["soft_skills"]
    if skills:
        rows = [skills[i:i + 3] + [""] * (3 - len(skills[i:i + 3])) for i in range(0, len(skills), 3)]
        grid = Table([[_p(s, s.body, f"• {_x(cell)}", cell) if cell else "" for cell in row] for row in rows],
                     colWidths=[width / 3] * 3)
        grid.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
        story += [heading("Skills"), grid]

    when = ParagraphStyle("when", parent=s.date, fontName="RzSans-Bold", textColor=accent)

    def item(date, flowables):
        table = Table([[_p(s, when, _x(date), date), flowables]], colWidths=[gutter, width - gutter])
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, 0), 0),
                                   ("RIGHTPADDING", (0, 0), (0, 0), 8), ("LEFTPADDING", (1, 0), (1, 0), 10),
                                   ("LINEBEFORE", (1, 0), (1, 0), 1.5, colors.HexColor(spec["soft"])),
                                   ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        return table

    story += [heading("Education"), item(view["education_meta"], [
        _p(s, s.title, _x(view["degree"]), view["degree"]), _p(s, s.sub, _x(view["college"]), view["college"])])]
    if view["experience"]:
        story.append(heading("Experience"))
        for job in view["experience"]:
            story.append(item(job["duration"], [_p(s, s.title, _x(job["role"]), job["role"]),
                                                _p(s, s.sub, _x(job["company"]), job["company"])]
                              + _bullets_with_symbol(s, job["bullets"])))
    if view["projects"]:
        story.append(heading("Projects"))
        for project in view["projects"]:
            body = [_p(s, s.title, _x(project["name"]), project["name"])]
            if project["technologies"]:
                body.append(_p(s, s.sub, _x(project["technologies"]), project["technologies"]))
            body += _bullets_with_symbol(s, project["bullets"])
            links = " · ".join(_link(link["href"], link["label"], spec["link"]) for link in project["links"])
            if links:
                body.append(_p(s, s.body, links))
            story.append(item("Project", body))
    if view["research"]:
        story.append(heading("Research"))
        for paper in view["research"]:
            body = [_p(s, s.title, _x(paper["title"]), paper["title"])]
            if paper["summary"]:
                body.append(_p(s, s.body, _x(paper["summary"]), paper["summary"]))
            if paper["href"]:
                body.append(_p(s, s.body, _link(paper["href"], "Read paper", spec["link"])))
            story.append(item(paper["meta"] or "Research", body))
    if view["certificates"]:
        story.append(heading("Certifications"))
        story += [_certificate(s, cert, spec["link"]) for cert in view["certificates"]]
    return story


def _footer_canvas(sidebar_width=None, colour=None):
    def draw(canvas, doc):
        if sidebar_width:
            canvas.saveState()
            canvas.setFillColor(colors.HexColor(colour))
            canvas.rect(0, 0, sidebar_width, PAGE_HEIGHT, stroke=0, fill=1)
            canvas.restoreState()
    return draw


def _build(resume: dict, template: str, theme: str, scale: float) -> tuple[bytes, int]:
    """Build the PDF and return (bytes, number of pages)."""
    _register_fonts()
    template = template if template in TEMPLATES else DEFAULT_TEMPLATE
    spec = get_template_spec(template, theme)
    spec["scale"] = scale
    view = build_view(resume)
    buffer = BytesIO()
    meta = {"title": f"{view['name']} - Resume", "author": view["name"],
            "subject": f"Resume ({template} template)", "creator": "Resumeora"}

    if spec["key"] == "creative":
        side, main, side_w = _creative(view, spec)
        pad = 12 * mm
        doc = BaseDocTemplate(buffer, pagesize=A4, leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0, **meta)
        first = PageTemplate("first", frames=[
            Frame(0, 0, side_w, PAGE_HEIGHT, leftPadding=pad * 0.8, rightPadding=pad * 0.6,
                  topPadding=pad * 1.2, bottomPadding=pad, id="side"),
            Frame(side_w, 0, PAGE_WIDTH - side_w, PAGE_HEIGHT, leftPadding=pad, rightPadding=pad,
                  topPadding=pad * 1.2, bottomPadding=pad, id="main"),
        ], onPage=_footer_canvas(side_w, spec["sidebar"]))
        later = PageTemplate("later", frames=[
            Frame(side_w, 0, PAGE_WIDTH - side_w, PAGE_HEIGHT, leftPadding=pad, rightPadding=pad,
                  topPadding=pad, bottomPadding=pad, id="main2"),
        ], onPage=_footer_canvas(10, spec["sidebar"]))
        doc.addPageTemplates([first, later])
        doc.build(side + [FrameBreak()] + main)
    else:
        layout = {"classic": _classic, "modern": _modern, "minimal": _minimal, "timeline": _timeline}[spec["key"]]
        doc = BaseDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                              topMargin=MARGIN, bottomMargin=MARGIN, **meta)
        doc.addPageTemplates([PageTemplate("page", frames=[
            Frame(MARGIN, MARGIN, PAGE_WIDTH - 2 * MARGIN, PAGE_HEIGHT - 2 * MARGIN, id="f",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)])])
        doc.build(layout(view, spec))
    return buffer.getvalue(), doc.page


def build_pdf(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME,
              scale: float = 1.0) -> bytes:
    """Return the resume as PDF bytes in the chosen template, theme and text scale."""
    return _build(resume, template, theme, scale)[0]


FIT_SCALES = (1.0, 0.95, 0.9, 0.85, 0.8)


def one_page_scale(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME) -> float:
    """The largest text scale (100% down to 80%) at which the PDF fits on one page.

    Returns 0.8 when even that is too long: the resume then simply flows onto
    a second page (content is never cut). The caller tells the user.
    """
    for scale in FIT_SCALES:
        if _build(resume, template, theme, scale)[1] == 1:
            return scale
    return FIT_SCALES[-1]


def pdf_pages(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME,
              scale: float = 1.0) -> int:
    """How many A4 pages the PDF has."""
    return _build(resume, template, theme, scale)[1]
