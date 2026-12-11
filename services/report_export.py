"""
PDF, Word and plain-text (.txt) files for reports and letters.

Every report in Resumeora (skill gap report, ATS and HR review, interview
practice, job match, career messages) is first turned into one simple
structure, and this file turns that structure into the three formats:

    report = {
        "title": "ATS and HR Review",
        "subtitle": "For: Data Analyst at Sample Corp",       # optional
        "note": "Scores are estimates, not guarantees.",       # optional
        "sections": [
            {"heading": "Summary", "paragraphs": ["..."], "bullets": ["..."],
             "table": [["Check", "Result"], ["Email", "Pass"]]},  # every key optional
        ],
    }

It also makes the plain-text version of a resume (resume_txt), which some
job portals ask for. Text comes from utils/resume_view.py, so it shows the
same checked content as the preview, PDF and Word files.
"""

import re
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape as _xml_escape

from docx import Document
from docx.shared import Mm, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.pdf_export import _register_fonts
from utils.resume_view import build_view

ACCENT = "#6D28D9"
HEADING = "#2E1065"
TEXT = "#1F1A2E"
MUTED = "#5B5670"
TXT_MIME = "text/plain"


def _sections(report: dict) -> list[dict]:
    return [s for s in report.get("sections", []) if isinstance(s, dict)]


def report_file_name(title: str, extension: str) -> str:
    """'ATS and HR Review' -> 'Resumeora_ATS_and_HR_Review.pdf'."""
    words = re.sub(r"[^\w\s-]", "", str(title), flags=re.UNICODE)
    return f"Resumeora_{re.sub(r'[\s-]+', '_', words).strip('_')[:60] or 'Report'}.{extension}"


# ---------- Plain text ----------

def report_txt(report: dict) -> bytes:
    lines = [report.get("title", "Report"), "=" * len(report.get("title", "Report"))]
    if report.get("subtitle"):
        lines.append(report["subtitle"])
    if report.get("note"):
        lines.append(f"Note: {report['note']}")
    for section in _sections(report):
        lines += ["", section.get("heading", "").upper(), "-" * len(section.get("heading", ""))]
        lines += [str(p) for p in section.get("paragraphs", [])]
        lines += [f"- {b}" for b in section.get("bullets", [])]
        for row in section.get("table", []):
            lines.append(" | ".join(str(cell) for cell in row))
    lines += ["", f"Created with Resumeora on {datetime.now().strftime('%d %b %Y')}"]
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")


def resume_txt(resume: dict) -> bytes:
    """The resume as plain text, in the usual resume order."""
    view = build_view(resume)
    lines = [view["name"], view["target_role"]]
    if view["headline"]:
        lines.append(view["headline"])
    lines.append(" | ".join(c["href"].replace("mailto:", "") if c["href"] else c["text"] for c in view["contacts"]))

    def heading(text):
        lines.extend(["", text.upper()])

    if view["summary"]:
        heading("Professional Summary")
        lines.append(view["summary"])
    heading("Education")
    lines.append(" - ".join(p for p in [view["degree"], view["college"], view["education_meta"]] if p))
    heading("Skills")
    lines.append("Technical: " + ", ".join(view["technical_skills"]))
    if view["soft_skills"]:
        lines.append("Soft skills: " + ", ".join(view["soft_skills"]))
    if view["projects"]:
        heading("Projects")
        for project in view["projects"]:
            lines.append(project["name"] + (f" ({project['technologies']})" if project["technologies"] else ""))
            lines += [f"- {b}" for b in project["bullets"]]
            lines += [f"  {link['label']}: {link['href']}" for link in project["links"]]
    if view["experience"]:
        heading("Experience")
        for job in view["experience"]:
            lines.append(" - ".join(p for p in [job["role"], job["company"], job["duration"]] if p))
            lines += [f"- {b}" for b in job["bullets"]]
    if view["certificates"]:
        heading("Certifications")
        for cert in view["certificates"]:
            lines.append(" - ".join(p for p in [cert["name"], cert["meta"], cert["href"]] if p))
    if view["research"]:
        heading("Research")
        for paper in view["research"]:
            lines.append(" - ".join(p for p in [paper["title"], paper["meta"]] if p))
            if paper["summary"]:
                lines.append(paper["summary"])
            if paper["href"]:
                lines.append(f"  {paper['href']}")
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")


# ---------- PDF ----------

def _pdf_styles():
    _register_fonts()
    body = ParagraphStyle("b", fontName="RzSans", fontSize=10, leading=14, textColor=colors.HexColor(TEXT),
                          spaceAfter=4)
    return {
        "body": body,
        "title": ParagraphStyle("t", parent=body, fontName="RzSans-Bold", fontSize=20, leading=24,
                                textColor=colors.HexColor(HEADING), spaceAfter=4),
        "sub": ParagraphStyle("s", parent=body, textColor=colors.HexColor(MUTED)),
        "note": ParagraphStyle("n", parent=body, fontName="RzSans-Italic", fontSize=9,
                               textColor=colors.HexColor(MUTED)),
        "h": ParagraphStyle("h", parent=body, fontName="RzSans-Bold", fontSize=12, leading=16,
                            textColor=colors.HexColor(ACCENT), spaceBefore=10, spaceAfter=4, keepWithNext=1),
        "bullet": ParagraphStyle("bl", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=2),
        "cell": ParagraphStyle("c", parent=body, fontSize=9, leading=12, spaceAfter=0),
    }


def _x(text) -> str:
    return _xml_escape(str(text)).replace("\n", "<br/>")


def report_pdf(report: dict) -> bytes:
    styles = _pdf_styles()
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title=report.get("title", "Report"),
                            author="Resumeora", creator="Resumeora")
    story = [Paragraph(_x(report.get("title", "Report")), styles["title"])]
    if report.get("subtitle"):
        story.append(Paragraph(_x(report["subtitle"]), styles["sub"]))
    if report.get("note"):
        story.append(Paragraph(_x(report["note"]), styles["note"]))
    width = A4[0] - 36 * mm
    for section in _sections(report):
        story.append(Paragraph(_x(section.get("heading", "")), styles["h"]))
        for paragraph in section.get("paragraphs", []):
            story.append(Paragraph(_x(paragraph), styles["body"]))
        for bullet in section.get("bullets", []):
            story.append(Paragraph(_x(bullet), styles["bullet"], bulletText="•"))
        rows = section.get("table", [])
        if rows:
            columns = max(len(row) for row in rows)
            data = [[Paragraph(_x(cell), styles["cell"]) for cell in list(row) + [""] * (columns - len(row))]
                    for row in rows]
            table = Table(data, colWidths=[width / columns] * columns, repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3EEFF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DDD0FB")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story += [table, Spacer(1, 4)]
    story += [Spacer(1, 10), Paragraph(f"Created with Resumeora on {datetime.now().strftime('%d %b %Y')}",
                                       styles["note"])]
    doc.build(story)
    return buffer.getvalue()


# ---------- Word ----------

def _rgb(hex_colour: str) -> RGBColor:
    return RGBColor.from_string(hex_colour.lstrip("#").upper())


def report_docx(report: dict) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    for side in ["left_margin", "right_margin", "top_margin", "bottom_margin"]:
        setattr(section, side, Mm(18))
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)
    doc.core_properties.title = report.get("title", "Report")
    doc.core_properties.comments = "Created with Resumeora"

    def add(text, size=10.5, bold=False, italic=False, colour=TEXT, style=None):
        paragraph = doc.add_paragraph(style=style)
        run = paragraph.add_run(str(text))
        run.font.size, run.font.bold, run.font.italic = Pt(size), bold, italic
        run.font.color.rgb = _rgb(colour)
        return paragraph

    add(report.get("title", "Report"), 20, bold=True, colour=HEADING)
    if report.get("subtitle"):
        add(report["subtitle"], colour=MUTED)
    if report.get("note"):
        add(report["note"], 9, italic=True, colour=MUTED)
    for part in _sections(report):
        add(part.get("heading", ""), 12.5, bold=True, colour=ACCENT)
        for paragraph in part.get("paragraphs", []):
            add(paragraph)
        for bullet in part.get("bullets", []):
            add(bullet, style="List Bullet")
        rows = part.get("table", [])
        if rows:
            columns = max(len(row) for row in rows)
            table = doc.add_table(rows=len(rows), cols=columns)
            table.style = "Table Grid"
            for r, row in enumerate(rows):
                for c, cell in enumerate(row):
                    table.cell(r, c).text = str(cell)
                    if r == 0:
                        for run in table.cell(r, c).paragraphs[0].runs:
                            run.font.bold = True
    add(f"Created with Resumeora on {datetime.now().strftime('%d %b %Y')}", 9, italic=True, colour=MUTED)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def report_files(report: dict) -> dict:
    """All three formats at once: {"pdf": bytes, "docx": bytes, "txt": bytes}."""
    return {"pdf": report_pdf(report), "docx": report_docx(report), "txt": report_txt(report)}
