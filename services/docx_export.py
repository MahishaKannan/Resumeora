"""
Word (.docx) download (Phase 6), built with python-docx.

The Word file follows the selected template as closely as Word allows:
- Classic ATS: one column, Arial, black text, ruled headings. No tables
  or colours, so applicant tracking systems read it easily.
- Modern Professional: a violet header band, accent headings with a side
  bar, violet dates. Calibri.
- Minimal Elegant: Georgia, centred name, section labels in a narrow left
  column, thin dividers.
- Creative Professional: two columns. A violet sidebar holds contact
  details, links, skills and certificates; the main column holds the rest.
- Executive Timeline: name left and contacts right, a tinted summary box,
  a skills grid and dated timeline entries with a coloured left rule.

Colour themes and the one-page text scale come from the same settings as
the preview and the PDF.

It reads the same checked structure as the preview (utils/resume_view.py),
so the content and the clickable links match the preview and the PDF.
"""

from io import BytesIO

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

from services.resume_templates import TEMPLATES, get_template_spec
from utils.profile_model import DEFAULT_TEMPLATE, DEFAULT_THEME
from utils.resume_view import build_view

PAGE_TEXT_WIDTH_MM = 210 - 2 * 16


def _rgb(hex_colour: str) -> RGBColor:
    return RGBColor.from_string(hex_colour.lstrip("#").upper())


def _set_cell_shading(cell, hex_colour: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), hex_colour.lstrip("#"))
    cell._tc.get_or_add_tcPr().append(shading)


def _no_table_borders(table) -> None:
    borders = OxmlElement("w:tblBorders")
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    table._tbl.tblPr.append(borders)


def _paragraph_border(paragraph, side: str, hex_colour: str, size: int = 8, space: int = 2) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    borders = p_pr.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        p_pr.append(borders)
    edge = OxmlElement(f"w:{side}")
    edge.set(qn("w:val"), "single")
    edge.set(qn("w:sz"), str(size))
    edge.set(qn("w:space"), str(space))
    edge.set(qn("w:color"), hex_colour.lstrip("#"))
    borders.append(edge)


class _Writer:
    """Adds styled text to a Word document (or a table cell) for one template."""

    def __init__(self, document, spec: dict):
        self.doc = document
        self.spec = spec
        self.font = spec["docx_font"]
        self.text = spec["text"]
        self.muted = spec["muted"]
        self.accent = spec["accent"]
        self.link_colour = spec["link"]
        self.scale = spec.get("scale", 1.0)  # one-page fit shrinks every font size by the same amount

    def run(self, paragraph, text, size=10, bold=False, italic=False, colour=None, font=None):
        run = paragraph.add_run(str(text))
        run.font.name = font or self.font
        run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), font or self.font)
        run.font.size = Pt(round(size * self.scale * 2) / 2)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = _rgb(colour or self.text)
        return run

    def link(self, paragraph, href, text, size=10, colour=None, bold=False):
        """A clickable hyperlink (Word needs a relationship id for the address)."""
        part = paragraph.part
        r_id = part.relate_to(href, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
        hyperlink = OxmlElement("w:hyperlink")
        hyperlink.set(qn("r:id"), r_id)
        new_run = OxmlElement("w:r")
        r_pr = OxmlElement("w:rPr")
        fonts = OxmlElement("w:rFonts")
        for attribute in ["w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"]:
            fonts.set(qn(attribute), self.font)
        r_pr.append(fonts)
        colour_el = OxmlElement("w:color")
        colour_el.set(qn("w:val"), (colour or self.link_colour).lstrip("#"))
        r_pr.append(colour_el)
        underline = OxmlElement("w:u")
        underline.set(qn("w:val"), "single")
        r_pr.append(underline)
        if bold:
            r_pr.append(OxmlElement("w:b"))
        size_el = OxmlElement("w:sz")
        size_el.set(qn("w:val"), str(int(round(size * self.scale * 2))))
        r_pr.append(size_el)
        new_run.append(r_pr)
        text_el = OxmlElement("w:t")
        text_el.text = str(text)
        text_el.set(qn("xml:space"), "preserve")
        new_run.append(text_el)
        hyperlink.append(new_run)
        paragraph._p.append(hyperlink)

    def para(self, container=None, align=None, space_after=2, space_before=0, keep_next=False):
        target = container if container is not None else self.doc
        paragraph = target.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.space_after = Pt(space_after)
        fmt.space_before = Pt(space_before)
        fmt.line_spacing = 1.1
        if keep_next:
            fmt.keep_with_next = True
        if align:
            paragraph.alignment = align
        return paragraph


def _column_widths(table, widths_mm) -> None:
    """Fix column widths (Word and LibreOffice both read them from every cell)."""
    table.autofit = False
    for row in table.rows:
        for cell, width in zip(row.cells, widths_mm):
            cell.width = Mm(width)
    for column, width in zip(table.columns, widths_mm):
        column.width = Mm(width)


def _first_paragraph(cell):
    """Table cells start with one empty paragraph: reuse it for the first line."""
    return cell.paragraphs[0]


def _contacts(writer, paragraph, view, colour=None, link_colour=None, size=9, separator=" · "):
    for i, contact in enumerate(view["contacts"]):
        if i:
            writer.run(paragraph, separator, size, colour=colour or writer.muted)
        if contact["href"]:
            writer.link(paragraph, contact["href"], contact["text"], size, link_colour)
        else:
            writer.run(paragraph, contact["text"], size, colour=colour or writer.muted)


def _title_with_right(writer, container, title, right_text="", right_links=None, width_mm=PAGE_TEXT_WIDTH_MM,
                      date_colour=None, date_bold=False, title_font=None):
    """Entry title on the left, date or links on the right (a right tab stop)."""
    paragraph = writer.para(container, space_before=3, space_after=0, keep_next=True)
    paragraph.paragraph_format.tab_stops.add_tab_stop(Mm(width_mm), WD_TAB_ALIGNMENT.RIGHT)
    writer.run(paragraph, title, 10.5, bold=True, font=title_font)
    if right_text or right_links:
        writer.run(paragraph, "\t", 9)
    if right_text:
        writer.run(paragraph, right_text, 9, bold=date_bold, italic=writer.spec["key"] == "minimal",
                   colour=date_colour or writer.muted)
    for i, link in enumerate(right_links or []):
        if i:
            writer.run(paragraph, " · ", 9, colour=writer.muted)
        writer.link(paragraph, link["href"], link["label"], 9)
    return paragraph


def _sub(writer, container, text):
    paragraph = writer.para(container, space_after=1, keep_next=True)
    writer.run(paragraph, text, 9, italic=writer.spec["key"] == "minimal", colour=writer.muted)


def _bullets(writer, container, bullets):
    for bullet in bullets:
        paragraph = writer.para(container, space_after=1)
        paragraph.paragraph_format.left_indent = Mm(5)
        paragraph.paragraph_format.first_line_indent = Mm(-3.5)
        writer.run(paragraph, "•  ", 10, colour=writer.accent if writer.spec["key"] != "classic" else writer.spec["heading"])
        writer.run(paragraph, bullet, 10)


def _certificate(writer, container, cert, colour=None, link_colour=None, size=10):
    paragraph = writer.para(container, space_after=2)
    writer.run(paragraph, cert["name"], size, bold=True, colour=colour)
    if cert["meta"]:
        writer.run(paragraph, f" · {cert['meta']}", size, colour=colour or writer.muted)
    if cert["href"]:
        writer.run(paragraph, " · ", size, colour=colour or writer.muted)
        writer.link(paragraph, cert["href"], "View certificate", size, link_colour)


def _sections(view, skip=()):
    order = [("Professional Summary", bool(view["summary"])), ("Education", True), ("Skills", True),
             ("Projects", bool(view["projects"])), ("Experience", bool(view["experience"])),
             ("Certifications", bool(view["certificates"])), ("Research", bool(view["research"]))]
    return [title for title, present in order if present and title not in skip]


def _section_body(writer, container, title, view, width_mm, date_colour=None, date_bold=False):
    if title == "Professional Summary":
        writer.run(writer.para(container, space_after=2), view["summary"], 10)
    elif title == "Education":
        _title_with_right(writer, container, view["degree"], view["education_meta"], width_mm=width_mm,
                          date_colour=date_colour, date_bold=date_bold)
        _sub(writer, container, view["college"])
    elif title == "Skills":
        paragraph = writer.para(container, space_after=1)
        writer.run(paragraph, "Technical: ", 10, bold=True)
        writer.run(paragraph, ", ".join(view["technical_skills"]), 10)
        if view["soft_skills"]:
            paragraph = writer.para(container, space_after=1)
            writer.run(paragraph, "Soft skills: ", 10, bold=True)
            writer.run(paragraph, ", ".join(view["soft_skills"]), 10)
    elif title == "Projects":
        for project in view["projects"]:
            _title_with_right(writer, container, project["name"], right_links=project["links"], width_mm=width_mm)
            if project["technologies"]:
                _sub(writer, container, project["technologies"])
            _bullets(writer, container, project["bullets"])
    elif title == "Experience":
        for job in view["experience"]:
            _title_with_right(writer, container, job["role"], job["duration"], width_mm=width_mm,
                              date_colour=date_colour, date_bold=date_bold)
            _sub(writer, container, job["company"])
            _bullets(writer, container, job["bullets"])
    elif title == "Certifications":
        for cert in view["certificates"]:
            _certificate(writer, container, cert)
    elif title == "Research":
        for paper in view["research"]:
            _title_with_right(writer, container, paper["title"], paper["meta"], width_mm=width_mm,
                              date_colour=date_colour, date_bold=date_bold)
            if paper["summary"]:
                writer.run(writer.para(container, space_after=1), paper["summary"], 10)
            if paper["href"]:
                writer.link(writer.para(container, space_after=2), paper["href"], "Read paper", 9.5)


# ---------- Layouts ----------

def _header_lines(writer, container, view, align, name_size, name_colour, role_colour, text_colour,
                  link_colour=None, name_font=None, role_upper=False, first=None):
    paragraph = first if first is not None else writer.para(container, align=align, space_after=0)
    paragraph.alignment = align
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.space_before = Pt(0)
    writer.run(paragraph, view["name"], name_size, bold=name_font is None, colour=name_colour, font=name_font)
    role = writer.para(container, align=align, space_after=0)
    role_run = writer.run(role, view["target_role"], 11 if not role_upper else 9, colour=role_colour)
    if role_upper:
        role_run.font.all_caps = True  # shown in capitals; the text itself stays as typed
        role_run.font.spacing = Pt(1.5)
    if view["headline"]:
        writer.run(writer.para(container, align=align, space_after=0), view["headline"], 9.5, italic=True,
                   colour=text_colour)
    contact = writer.para(container, align=align, space_before=4, space_after=4)
    _contacts(writer, contact, view, colour=text_colour, link_colour=link_colour)


def _classic(doc, spec, view):
    w = _Writer(doc, spec)
    _header_lines(w, None, view, WD_ALIGN_PARAGRAPH.CENTER, 20, spec["heading"], spec["heading"], "#444444",
                  link_colour=spec["link"])
    for title in _sections(view):
        heading = w.para(space_before=8, space_after=4, keep_next=True)
        w.run(heading, title.upper(), 10.5, bold=True, colour=spec["heading"])
        _paragraph_border(heading, "bottom", spec["heading"], 8, 1)
        _section_body(w, None, title, view, PAGE_TEXT_WIDTH_MM)


def _modern(doc, spec, view):
    w = _Writer(doc, spec)
    band = doc.add_table(rows=1, cols=1)
    band.alignment = WD_TABLE_ALIGNMENT.CENTER
    _no_table_borders(band)
    cell = band.cell(0, 0)
    _set_cell_shading(cell, spec["band"])
    first = _first_paragraph(cell)
    _header_lines(w, cell, view, WD_ALIGN_PARAGRAPH.LEFT, 22, "#FFFFFF", spec["soft"], "#F8F7FF",
                  link_colour="#FFFFFF", first=first)
    for title in _sections(view):
        heading = w.para(space_before=10, space_after=4, keep_next=True)
        heading.paragraph_format.left_indent = Mm(2)
        _paragraph_border(heading, "left", spec["accent"], 24, 6)
        w.run(heading, title.upper(), 10.5, bold=True, colour=spec["heading"])
        _section_body(w, None, title, view, PAGE_TEXT_WIDTH_MM, date_colour=spec["accent"], date_bold=True)


def _minimal(doc, spec, view):
    w = _Writer(doc, spec)
    _header_lines(w, None, view, WD_ALIGN_PARAGRAPH.CENTER, 24, spec["heading"], spec["accent"], spec["muted"],
                  name_font="Georgia", role_upper=True)
    label_mm, content_mm = 36, PAGE_TEXT_WIDTH_MM - 36
    for title in _sections(view):
        table = doc.add_table(rows=1, cols=2)
        _no_table_borders(table)
        _column_widths(table, [label_mm, content_mm])
        label_cell, content_cell = table.cell(0, 0), table.cell(0, 1)
        label = _first_paragraph(label_cell)
        w.run(label, title.upper(), 8, colour=spec["accent"]).font.spacing = Pt(1.5)
        body_first = _first_paragraph(content_cell)
        _section_body(w, content_cell, title, view, content_mm - 5)
        if not body_first.text and len(content_cell.paragraphs) > 1:
            body_first._p.getparent().remove(body_first._p)  # drop the cell's empty first line
        divider = w.para(space_before=2, space_after=2)
        _paragraph_border(divider, "bottom", "#E5DFE8", 4, 1)


def _creative(doc, spec, view):
    w = _Writer(doc, spec)
    table = doc.add_table(rows=1, cols=2)
    _no_table_borders(table)
    side_mm, main_mm = 62, PAGE_TEXT_WIDTH_MM - 62
    _column_widths(table, [side_mm, main_mm])
    side, main = table.cell(0, 0), table.cell(0, 1)
    _set_cell_shading(side, spec["sidebar"])
    light, pink = "#F5F3FF", spec["soft"]
    first = _first_paragraph(side)
    first.paragraph_format.space_after = Pt(0)
    w.run(first, view["name"], 18, bold=True, colour="#FFFFFF")
    w.run(w.para(side, space_after=0), view["target_role"], 11, colour=pink)
    if view["headline"]:
        w.run(w.para(side, space_after=0), view["headline"], 9, italic=True, colour=light)

    def side_heading(text):
        w.run(w.para(side, space_before=10, space_after=3, keep_next=True), text, 9.5, bold=True, colour=pink)

    side_heading("CONTACT")
    for contact in view["contacts"]:
        paragraph = w.para(side, space_after=1)
        if contact["href"]:
            w.link(paragraph, contact["href"], contact["text"], 9, "#FFFFFF")
        else:
            w.run(paragraph, contact["text"], 9, colour=light)
    side_heading("SKILLS")
    w.run(w.para(side, space_after=2), " · ".join(view["technical_skills"]), 9, colour=light)
    if view["soft_skills"]:
        w.run(w.para(side, space_after=2), " · ".join(view["soft_skills"]), 9, colour=light)
    if view["certificates"]:
        side_heading("CERTIFICATIONS")
        for cert in view["certificates"]:
            _certificate(w, side, cert, colour=light, link_colour="#FFFFFF", size=9)

    for i, title in enumerate(_sections(view, skip=("Skills", "Certifications"))):
        heading = _first_paragraph(main) if i == 0 else w.para(main, space_before=10, space_after=4, keep_next=True)
        heading.paragraph_format.space_after = Pt(4)
        w.run(heading, "— ", 10.5, bold=True, colour=spec["accent"])
        w.run(heading, title.upper(), 10.5, bold=True, colour=spec["heading"])
        _section_body(w, main, title, view, main_mm - 5, date_colour=spec["accent"], date_bold=True)


def _timeline(doc, spec, view):
    w = _Writer(doc, spec)
    header = doc.add_table(rows=1, cols=2)
    _no_table_borders(header)
    _column_widths(header, [PAGE_TEXT_WIDTH_MM * 0.6, PAGE_TEXT_WIDTH_MM * 0.4])
    left, right = header.cell(0, 0), header.cell(0, 1)
    _header_lines(w, left, view, WD_ALIGN_PARAGRAPH.LEFT, 22, spec["heading"], spec["accent"], spec["muted"],
                  first=_first_paragraph(left))
    contact_par = left.paragraphs[-1]
    contact_par._p.getparent().remove(contact_par._p)  # contacts go in the right column instead
    for i, contact in enumerate(view["contacts"]):
        paragraph = _first_paragraph(right) if i == 0 else w.para(right, space_after=0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if contact["href"]:
            w.link(paragraph, contact["href"], contact["text"], 9)
        else:
            w.run(paragraph, contact["text"], 9, colour=spec["muted"])
    rule = w.para(space_after=4)
    _paragraph_border(rule, "bottom", spec["accent"], 18, 1)
    if view["summary"]:
        box = doc.add_table(rows=1, cols=1)
        _no_table_borders(box)
        cell = box.cell(0, 0)
        _set_cell_shading(cell, spec["tint"])
        w.run(_first_paragraph(cell), view["summary"], 10)

    def heading(title):
        paragraph = w.para(space_before=10, space_after=4, keep_next=True)
        w.run(paragraph, title.upper(), 10.5, bold=True, colour=spec["heading"])

    gutter, body_mm = 27, PAGE_TEXT_WIDTH_MM - 27

    def item(date):
        table = doc.add_table(rows=1, cols=2)
        _no_table_borders(table)
        _column_widths(table, [gutter, body_mm])
        when = _first_paragraph(table.cell(0, 0))
        when.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        w.run(when, date, 9, bold=True, colour=spec["accent"])
        body = table.cell(0, 1)
        _cell_left_border(body, spec["soft"])
        return body

    skills = view["technical_skills"] + view["soft_skills"]
    if skills:
        heading("Skills")
        rows = (len(skills) + 2) // 3
        grid = doc.add_table(rows=rows, cols=3)
        _no_table_borders(grid)
        for index, skill in enumerate(skills):
            w.run(_first_paragraph(grid.cell(index // 3, index % 3)), f"• {skill}", 10)
    heading("Education")
    body = item(view["education_meta"])
    _title_into(w, body, view["degree"])
    _sub(w, body, view["college"])
    if view["experience"]:
        heading("Experience")
        for job in view["experience"]:
            body = item(job["duration"])
            _title_into(w, body, job["role"])
            _sub(w, body, job["company"])
            _bullets(w, body, job["bullets"])
    if view["projects"]:
        heading("Projects")
        for project in view["projects"]:
            body = item("Project")
            _title_into(w, body, project["name"])
            if project["technologies"]:
                _sub(w, body, project["technologies"])
            _bullets(w, body, project["bullets"])
            if project["links"]:
                paragraph = w.para(body, space_after=2)
                for i, link in enumerate(project["links"]):
                    if i:
                        w.run(paragraph, " · ", 9, colour=spec["muted"])
                    w.link(paragraph, link["href"], link["label"], 9)
    if view["research"]:
        heading("Research")
        for paper in view["research"]:
            body = item(paper["meta"] or "Research")
            _title_into(w, body, paper["title"])
            if paper["summary"]:
                w.run(w.para(body, space_after=1), paper["summary"], 10)
            if paper["href"]:
                w.link(w.para(body, space_after=2), paper["href"], "Read paper", 9.5)
    if view["certificates"]:
        heading("Certifications")
        for cert in view["certificates"]:
            _certificate(w, None, cert)


def _title_into(writer, cell, text):
    """Bold entry title in the first (empty) paragraph of a timeline cell."""
    paragraph = _first_paragraph(cell)
    writer.run(paragraph, text, 10.5, bold=True)


def _cell_left_border(cell, hex_colour):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "12")
    left.set(qn("w:color"), hex_colour.lstrip("#"))
    borders.append(left)
    tc_pr.append(borders)


def build_docx(resume: dict, template: str = DEFAULT_TEMPLATE, theme: str = DEFAULT_THEME,
               scale: float = 1.0) -> bytes:
    """Return the resume as Word (.docx) bytes in the chosen template, theme and text scale."""
    template = template if template in TEMPLATES else DEFAULT_TEMPLATE
    spec = get_template_spec(template, theme)
    spec["scale"] = scale
    view = build_view(resume)
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    for side in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
        setattr(section, side, Mm(16))
    normal = doc.styles["Normal"]
    normal.font.name = spec["docx_font"]
    normal.font.size = Pt(10)
    props = doc.core_properties
    props.title, props.author = f"{view['name']} - Resume", view["name"]
    props.subject, props.comments = f"Resume ({template} template)", "Created with Resumeora"
    {"classic": _classic, "modern": _modern, "minimal": _minimal, "creative": _creative,
     "timeline": _timeline}[spec["key"]](doc, spec, view)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
