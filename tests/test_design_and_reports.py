"""
Client requirements 6 and 7: five layouts, seven colour themes, one-page
fit, and PDF / Word / TXT downloads for resumes and reports.
Fictional data only.
"""

import io
import os
import sys

import pytest
from docx import Document
from pypdf import PdfReader

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from components.resume_preview import resume_html  # noqa: E402
from services.docx_export import build_docx  # noqa: E402
from services.export_files import make_exports  # noqa: E402
from services.pdf_export import build_pdf, one_page_scale, pdf_pages  # noqa: E402
from services.report_export import (  # noqa: E402
    report_docx,
    report_file_name,
    report_pdf,
    report_txt,
    resume_txt,
)
from services.resume_generator import draft_resume  # noqa: E402
from services.resume_templates import THEMES, TEMPLATES, css_variables, get_template_spec  # noqa: E402
from tests.sample_data import make_profile_v2  # noqa: E402
from utils.profile_model import THEME_NAMES, TEMPLATE_NAMES  # noqa: E402


def resume():
    return draft_resume(make_profile_v2())


def long_resume():
    profile = make_profile_v2()
    text = "Built and documented a feature for the student portal using Python and Streamlit. " * 2
    profile["projects"] = [{"name": f"Project {i}", "technologies": "Python, Streamlit", "github_url": "",
                            "demo_url": "", "description": text.strip()} for i in range(4)]
    return draft_resume(profile)


def very_long_resume():
    profile = make_profile_v2()
    text = "Built and documented a feature for the student portal using Python and Streamlit. " * 4
    profile["projects"] = [{"name": f"Project {i}", "technologies": "Python", "github_url": "",
                            "demo_url": "", "description": text.strip()} for i in range(8)]
    return draft_resume(profile)


def pdf_text(data):
    return " ".join(" ".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages).split())


def test_seven_colour_themes_plus_template_colours():
    assert len(THEMES) == 7
    assert THEME_NAMES[0] == "Template colours" and THEME_NAMES[1:] == list(THEMES)


@pytest.mark.parametrize("theme", list(THEMES))
def test_each_theme_changes_the_colours_of_modern_template(theme):
    spec = get_template_spec("Modern Professional", theme)
    assert spec["accent"] == THEMES[theme]["accent"] and spec["band"] == THEMES[theme]["band"]
    html = resume_html(resume(), "Modern Professional", theme)
    assert f"--rv-accent: {THEMES[theme]['accent']}" in html
    assert f"{theme} theme" in html


def test_theme_never_adds_a_band_or_sidebar_to_templates_without_one():
    for theme in THEMES:
        assert get_template_spec("Classic ATS", theme)["band"] is None
        assert get_template_spec("Minimal Elegant", theme)["sidebar"] is None


def test_unknown_theme_keeps_template_colours():
    spec = get_template_spec("Creative Professional", "Neon Pink")
    assert spec["accent"] == TEMPLATES["Creative Professional"]["accent"]
    assert spec["theme"] == "Template colours"


def test_theme_does_not_change_layout():
    plain = resume_html(resume(), "Executive Timeline")
    themed = resume_html(resume(), "Executive Timeline", "Emerald Green")
    strip = lambda h: h.split('style="')[0] + h.split('">', 2)[-1]  # noqa: E731
    assert plain.count("rv-tl-item") == themed.count("rv-tl-item")
    assert strip(plain).count("<li>") == strip(themed).count("<li>")


def test_css_variables_only_contain_hex_colours():
    text = css_variables(get_template_spec("Modern Professional", "Ocean Blue"))
    for part in text.split("; "):
        name, value = part.split(": ")
        assert name.startswith("--rv-") and value.startswith("#") and len(value) == 7


@pytest.mark.parametrize("theme", ["Crimson Red", "Teal Lagoon"])
def test_theme_colour_reaches_pdf_and_word(theme):
    data = build_docx(resume(), "Modern Professional", theme)
    xml = Document(io.BytesIO(data)).element.xml
    assert THEMES[theme]["band"].lstrip("#") in xml.upper()
    assert build_pdf(resume(), "Modern Professional", theme).startswith(b"%PDF")


def test_timeline_layout_in_all_three_outputs():
    r = resume()
    html = resume_html(r, "Executive Timeline")
    assert "rv-tl-header" in html and "rv-skill-grid" in html and "rv-summary-box" in html
    text = pdf_text(build_pdf(r, "Executive Timeline"))
    for fact in ["Asha Kumar", "Wyntrix Innovations", "Resumeora", "Python Basics"]:
        assert fact in text
    doc = Document(io.BytesIO(build_docx(r, "Executive Timeline")))
    assert len(doc.tables) >= 3  # header, timeline entries, skills grid


def test_short_resume_fits_at_full_size():
    assert one_page_scale(resume(), "Classic ATS") == 1.0


def test_one_page_fit_shrinks_a_slightly_long_resume_to_one_page():
    r = long_resume()
    assert pdf_pages(r, "Modern Professional") >= 2
    scale = one_page_scale(r, "Modern Professional")
    assert 0.8 <= scale < 1.0
    assert pdf_pages(r, "Modern Professional", scale=scale) == 1


def test_one_page_fit_never_cuts_content():
    r = very_long_resume()
    scale = one_page_scale(r, "Classic ATS")
    assert scale == 0.8
    text = pdf_text(build_pdf(r, "Classic ATS", scale=scale))
    assert "Project 7" in text  # last project is still there, on page 2


def test_make_exports_reports_scale_and_pages_and_scales_word_too():
    r = long_resume()
    files = make_exports(r, "Modern Professional", one_page=True)
    assert files["scale"] < 1 and files["pages"] == 1
    normal = make_exports(r, "Modern Professional")
    assert normal["scale"] == 1.0 and normal["pages"] == 0
    small = Document(io.BytesIO(files["docx"]))
    big = Document(io.BytesIO(normal["docx"]))
    size = lambda d: max(r.font.size.pt for p in d.paragraphs for r in p.runs if r.font.size)  # noqa: E731
    assert size(small) < size(big)


def test_preview_shows_one_page_badge_and_scale():
    html = resume_html(resume(), "Classic ATS", scale=0.9)
    assert "Fitted to one page" in html and 'data-scale="0.90"' in html
    assert "Fitted to one page" not in resume_html(resume(), "Classic ATS")


@pytest.mark.parametrize("template", TEMPLATE_NAMES)
def test_txt_resume_has_every_section_and_link(template):
    files = make_exports(resume(), template)
    text = files["txt"].decode("utf-8")
    for heading in ["PROFESSIONAL SUMMARY", "EDUCATION", "SKILLS", "PROJECTS", "EXPERIENCE",
                    "CERTIFICATIONS", "RESEARCH"]:
        assert heading in text
    assert "https://github.com/asha/resumeora" in text and "asha@example.com" in text
    assert "<" not in text  # plain text, no HTML


def test_txt_resume_uses_windows_line_endings_for_notepad():
    assert b"\r\n" in resume_txt(resume())


REPORT = {"title": "ATS and HR Review", "subtitle": "For: Data Analyst", "note": "Scores are estimates.",
          "sections": [{"heading": "Checks", "paragraphs": ["Overall good."], "bullets": ["Add a summary"],
                        "table": [["Check", "Result"], ["Email", "Pass"], ["Links <ok>", "Pass & fine"]]}]}


def test_report_pdf_contains_all_text():
    text = pdf_text(report_pdf(REPORT))
    for part in ["ATS and HR Review", "For: Data Analyst", "Scores are estimates.", "Checks", "Overall good.",
                 "Add a summary", "Email", "Links <ok>", "Pass & fine"]:
        assert part in text


def test_report_docx_contains_text_and_table():
    doc = Document(io.BytesIO(report_docx(REPORT)))
    text = " ".join(p.text for p in doc.paragraphs)
    assert "ATS and HR Review" in text and "Add a summary" in text
    assert doc.tables[0].cell(2, 0).text == "Links <ok>"


def test_report_txt_is_plain_and_complete():
    text = report_txt(REPORT).decode("utf-8")
    assert "ATS AND HR REVIEW" in text.upper() and "- Add a summary" in text and "Email | Pass" in text


def test_report_file_name_is_safe():
    assert report_file_name("ATS / HR: Review!", "pdf") == "Resumeora_ATS_HR_Review.pdf"
    assert report_file_name("", "txt") == "Resumeora_Report.txt"


def test_draft_resume_uses_only_the_users_words():
    profile = make_profile_v2()
    r = draft_resume(profile)
    assert r["draft"] is True
    assert r["summary"] == profile["career"]["objective"]
    joined = " ".join(r["projects"][0]["bullets"])
    assert joined == profile["projects"][0]["description"]
