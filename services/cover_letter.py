"""
Cover letter builder (Phase 7).

The user writes the letter in their own words; Resumeora lays it out as
a proper business letter, fills in their saved name and contact details,
checks it, and exports it as PDF or Word. No AI is used here: AI-written
cover letters are a planned future feature, and nothing on the page
pretends otherwise.

Since the client upgrade the letter can also be drafted by Gemini (see
services/cover_letter_ai.py); the draft fills the same editable boxes, so
the user always reviews and changes it before downloading. Downloads:
PDF and Word (with a letterhead) and plain text.

A letter is a plain dict (see empty_letter()). Building and checking
are separate from Streamlit so they can be tested on their own.
"""

from io import BytesIO
from xml.sax.saxutils import escape as _x

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

from services.export_files import export_file_name
from services.pdf_export import _register_fonts
from utils.validators import is_valid_email

LETTER_FIELDS = ["name", "email", "phone", "location", "date", "manager", "company",
                 "company_location", "role", "opening", "body", "closing", "sign_off"]
REQUIRED = {"name": "Your name", "company": "Company name", "role": "Job title", "body": "Main paragraph"}
MAX_FIELD_LENGTH = {"opening": 1500, "body": 4000, "closing": 1500}
DEFAULT_SIGN_OFF = "Sincerely,"
SIGN_OFFS = ["Sincerely,", "Kind regards,", "Best regards,", "Yours faithfully,"]
IDEAL_WORDS = (250, 400)


def empty_letter(profile: dict | None = None) -> dict:
    """A new letter. Name and contact details come from the saved profile, if any."""
    personal = (profile or {}).get("personal", {})
    career = (profile or {}).get("career", {})
    letter = {field: "" for field in LETTER_FIELDS}
    letter.update({
        "name": personal.get("name", ""), "email": personal.get("email", ""),
        "phone": personal.get("phone", ""), "location": personal.get("location", ""),
        "role": career.get("target_role", ""), "sign_off": DEFAULT_SIGN_OFF,
    })
    return letter


def word_count(letter: dict) -> int:
    return sum(len(letter.get(part, "").split()) for part in ["opening", "body", "closing"])


def validate_letter(letter: dict) -> list[str]:
    """Return friendly error messages (an empty list means the letter is ready)."""
    errors = [f"{label} is required." for field, label in REQUIRED.items() if not letter.get(field, "").strip()]
    if letter.get("email") and not is_valid_email(letter["email"]):
        errors.append("Email address doesn't look right (example: name@example.com).")
    for field, limit in MAX_FIELD_LENGTH.items():
        if len(letter.get(field, "")) > limit:
            errors.append(f"The {field} paragraph is too long (max {limit} characters).")
    return errors


def greeting(letter: dict) -> str:
    manager = letter.get("manager", "").strip()
    return f"Dear {manager}," if manager else "Dear Hiring Manager,"


def paragraphs(letter: dict) -> list[str]:
    """The letter's paragraphs in order. Blank lines inside a box start a new paragraph."""
    result = []
    for part in ["opening", "body", "closing"]:
        for chunk in letter.get(part, "").replace("\r\n", "\n").split("\n\n"):
            if chunk.strip():
                result.append(" ".join(chunk.split()))
    return result


def contact_line(letter: dict) -> str:
    return " · ".join(v for v in [letter.get("email", ""), letter.get("phone", ""), letter.get("location", "")] if v)


def recipient_lines(letter: dict) -> list[str]:
    lines = [letter.get("manager", ""), letter.get("company", ""), letter.get("company_location", "")]
    return [line for line in lines if line.strip()]


def subject_line(letter: dict) -> str:
    return f"Application for {letter['role']}" if letter.get("role") else ""


# ---------- Downloads ----------

def letter_pdf(letter: dict) -> bytes:
    _register_fonts()
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=22 * mm, rightMargin=22 * mm,
                            topMargin=20 * mm, bottomMargin=20 * mm,
                            title=f"{letter['name']} - Cover Letter", author=letter["name"], creator="Resumeora")
    body = ParagraphStyle("b", fontName="RzSans", fontSize=10.5, leading=15.5, textColor=colors.HexColor("#1F1A2E"),
                          spaceAfter=9)
    name = ParagraphStyle("n", parent=body, fontName="RzSans-Bold", fontSize=20, leading=24,
                          textColor=colors.HexColor("#2E1065"), spaceAfter=2)
    muted = ParagraphStyle("m", parent=body, fontSize=9.5, textColor=colors.HexColor("#5B5670"), spaceAfter=0)
    story = [Paragraph(_x(letter["name"]), name)]
    if contact_line(letter):
        story.append(Paragraph(_x(contact_line(letter)), muted))
    story += [HRFlowable(width="100%", thickness=1.2, color=colors.HexColor("#7C3AED"), spaceBefore=8, spaceAfter=12)]
    if letter.get("date"):
        story.append(Paragraph(_x(letter["date"]), body))
    for line in recipient_lines(letter):
        story.append(Paragraph(_x(line), ParagraphStyle("r", parent=body, spaceAfter=0)))
    story.append(Spacer(1, 10))
    if subject_line(letter):
        story.append(Paragraph(f"<b>{_x(subject_line(letter))}</b>", body))
    story.append(Paragraph(_x(greeting(letter)), body))
    story += [Paragraph(_x(p), body) for p in paragraphs(letter)]
    story += [Spacer(1, 4), Paragraph(_x(letter.get("sign_off") or DEFAULT_SIGN_OFF), body),
              Paragraph(f"<b>{_x(letter['name'])}</b>", body)]
    doc.build(story)
    return buffer.getvalue()


def letter_docx(letter: dict) -> bytes:
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Mm(22)
    section.top_margin = section.bottom_margin = Mm(20)
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    doc.core_properties.title = f"{letter['name']} - Cover Letter"
    doc.core_properties.author = letter["name"]

    def para(text="", size=11, bold=False, colour="1F1A2E", after=8):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(after)
        if text:
            run = paragraph.add_run(text)
            run.font.size, run.font.bold = Pt(size), bold
            run.font.color.rgb = RGBColor.from_string(colour)
        return paragraph

    para(letter["name"], 20, True, "2E1065", 0)
    if contact_line(letter):
        line = para(contact_line(letter), 9.5, colour="5B5670", after=6)
        border = line._p.get_or_add_pPr()
        bdr, bottom = OxmlElement("w:pBdr"), OxmlElement("w:bottom")
        for key, value in {"w:val": "single", "w:sz": "10", "w:space": "6", "w:color": "7C3AED"}.items():
            bottom.set(qn(key), value)
        bdr.append(bottom)
        border.append(bdr)
    para(after=4)
    if letter.get("date"):
        para(letter["date"])
    for line in recipient_lines(letter):
        para(line, after=0)
    para(after=4)
    if subject_line(letter):
        para(subject_line(letter), bold=True)
    para(greeting(letter))
    for text in paragraphs(letter):
        para(text)
    para(letter.get("sign_off") or DEFAULT_SIGN_OFF, after=2)
    para(letter["name"], bold=True)
    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def letter_file_name(letter: dict, extension: str) -> str:
    return export_file_name(letter.get("name", ""), "Cover Letter", extension).replace("_Resume_", "_")


def letter_txt(letter: dict) -> bytes:
    """The letter as plain text (for pasting into job portals or emails)."""
    lines = [letter.get("name", ""), contact_line(letter), ""]
    if letter.get("date"):
        lines += [letter["date"], ""]
    recipient = recipient_lines(letter)
    if recipient:
        lines += recipient + [""]
    if subject_line(letter):
        lines += [subject_line(letter), ""]
    lines += [greeting(letter), ""]
    for paragraph in paragraphs(letter):
        lines += [paragraph, ""]
    lines += [letter.get("sign_off") or DEFAULT_SIGN_OFF, letter.get("name", "")]
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")
