"""
Phase 6 tests: PDF and Word downloads in all four templates and both
writing styles. A fake Gemini and fictional data are used.
"""

import html
import io
import re
import json
import os
import sys
import zipfile

import pytest
from docx import Document
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import services.ai_service as ai_service  # noqa: E402
from services import export_files  # noqa: E402
from services.docx_export import build_docx  # noqa: E402
from services.export_files import export_file_name, make_exports  # noqa: E402
from services.pdf_export import build_pdf  # noqa: E402
from services.resume_generator import generate_resume  # noqa: E402
from tests.sample_data import make_profile, make_profile_v2  # noqa: E402
from utils.profile_model import TEMPLATE_NAMES  # noqa: E402

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
ANSWER = {"summary": "Python developer building AI tools.",
          "projects": [{"index": 0, "bullets": ["Built an AI resume generator with Python and Streamlit."]}],
          "experience": [{"index": 0, "bullets": ["Building an AI resume generator using Gemini."]}],
          "research": [{"index": 0, "summary": "Keeping facts while improving wording."}]}
FACTS = ["Asha Kumar", "Python Developer", "Final-year CSE student", "asha@example.com", "+91 98765 43210",
         "Chennai, India", "B.Tech Computer Science", "ABC College of Engineering", "CGPA 8.6", "Teamwork",
         "Resumeora", "Python, Streamlit, Gemini", "Weather App", "Generative AI Intern",
         "Wyntrix Innovations", "Dec 2026 - Feb 2027", "Python Basics", "Coursera",
         "Fact-safe resume generation", "Student AI Symposium", "Python developer building AI tools.",
         "Built an AI resume generator with Python and Streamlit."]
LINKS = {"mailto:asha@example.com", "https://www.linkedin.com/in/asha", "https://github.com/asha",
         "https://leetcode.com/u/asha", "https://asha.dev", "https://github.com/asha/resumeora",
         "https://resumeora.streamlit.app", "https://coursera.org/verify/ABC123", "https://doi.org/10.1000/xyz"}


def make_resume(style="Professional", profile=None):
    return generate_resume(profile or make_profile_v2(), lambda **kw: json.dumps(ANSWER), style)


def pdf_text_and_links(data: bytes):
    reader = PdfReader(io.BytesIO(data))
    text = " ".join(page.extract_text() for page in reader.pages)
    links = set()
    for page in reader.pages:
        for annot in page.get("/Annots", []) or []:
            action = annot.get_object().get("/A")
            if action and "/URI" in action:
                links.add(action["/URI"])
    return " ".join(text.split()), links, len(reader.pages)


def docx_text_and_links(data: bytes):
    """All text of the Word file (paragraphs, tables and link text), its links and the document."""
    doc = Document(io.BytesIO(data))
    links = {rel.target_ref for rel in doc.part.rels.values() if "hyperlink" in rel.reltype}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    paragraphs = ["".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", chunk)) for chunk in xml.split("</w:p>")]
    return html.unescape(" ".join(" ".join(paragraphs).split())), links, doc


@pytest.mark.parametrize("style", ["Professional", "Impressive"])
@pytest.mark.parametrize("template", TEMPLATE_NAMES)
def test_pdf_has_every_section_fact_and_clickable_link(template, style):
    data = build_pdf(make_resume(style), template)
    assert data.startswith(b"%PDF")
    text, links, _ = pdf_text_and_links(data)
    for fact in FACTS:
        assert fact in text, f"{fact} missing from {template} PDF"
    assert LINKS <= links, LINKS - links


@pytest.mark.parametrize("style", ["Professional", "Impressive"])
@pytest.mark.parametrize("template", TEMPLATE_NAMES)
def test_word_has_every_section_fact_and_clickable_link(template, style):
    data = build_docx(make_resume(style), template)
    assert data[:2] == b"PK"
    text, links, _ = docx_text_and_links(data)
    for fact in FACTS:
        assert fact in text, f"{fact} missing from {template} Word file"
    assert LINKS <= links, LINKS - links


def test_templates_keep_their_design_in_word_and_pdf():
    resume = make_resume()
    fonts = {}
    for name in TEMPLATE_NAMES:
        _, _, doc = docx_text_and_links(build_docx(resume, name))
        fonts[name] = doc.styles["Normal"].font.name
        tables = len(doc.tables)
        if name == "Classic ATS":
            assert tables == 0  # ATS-friendly: no tables or columns
        else:
            assert tables >= 1  # header band, label column or sidebar
    assert fonts == {"Classic ATS": "Arial", "Modern Professional": "Calibri",
                     "Minimal Elegant": "Georgia", "Creative Professional": "Calibri",
                     "Executive Timeline": "Calibri"}
    pdfs = {name: build_pdf(resume, name) for name in TEMPLATE_NAMES}
    assert len({len(d) for d in pdfs.values()}) == 5  # five different designs
    assert b"Times-Roman" in pdfs["Minimal Elegant"] and b"Times-Roman" not in pdfs["Classic ATS"]


def test_long_resume_flows_onto_more_pages_without_losing_text():
    profile = make_profile_v2()
    long_text = "Built and documented a feature for the student portal using Python and Streamlit. " * 3
    profile["projects"] = [{"name": f"Project {i}", "technologies": "Python, Streamlit", "github_url": "",
                            "demo_url": "", "description": long_text.strip()} for i in range(8)]
    answer = dict(ANSWER, projects=[{"index": i, "bullets": [long_text.strip()] * 4} for i in range(8)])
    resume = generate_resume(profile, lambda **kw: json.dumps(answer))
    for name in TEMPLATE_NAMES:
        text, _, pages = pdf_text_and_links(build_pdf(resume, name))
        assert pages >= 2, name
        for i in range(8):
            assert f"Project {i}" in text, f"Project {i} cut off in {name}"
        assert text.count("documented a feature") >= 8 * 4 * 3
        docx_text, _, _ = docx_text_and_links(build_docx(resume, name))
        assert docx_text.count("documented a feature") == 8 * 4 * 3


def test_older_resume_and_unusual_text_still_export():
    resume = make_resume(profile=make_profile())
    profile = make_profile_v2()
    profile["personal"]["name"] = "Ánanya <O'Neil> & Co ₹ மகிழ்"
    odd = make_resume(profile=profile)
    for name in TEMPLATE_NAMES:
        assert build_pdf(resume, name).startswith(b"%PDF")
        assert build_docx(resume, name)[:2] == b"PK"
        assert build_pdf(odd, name).startswith(b"%PDF")
        text, _, _ = docx_text_and_links(build_docx(odd, name))
        assert "Ánanya <O'Neil> & Co ₹ மகிழ்" in text


def test_unsafe_links_are_not_exported():
    profile = make_profile_v2()
    profile["research"][0]["url"] = "javascript:alert(1)"
    resume = make_resume(profile=profile)
    for name in TEMPLATE_NAMES:
        _, pdf_links, _ = pdf_text_and_links(build_pdf(resume, name))
        _, docx_links, _ = docx_text_and_links(build_docx(resume, name))
        assert not any("javascript" in link for link in pdf_links | docx_links)


def test_file_names_are_sensible():
    assert export_file_name("Asha Kumar", "Classic ATS", "pdf") == "Asha_Kumar_Resume_Classic_ATS.pdf"
    assert export_file_name("A/B:C*?", "Modern Professional", "docx") == "ABC_Resume_Modern_Professional.docx"
    assert export_file_name("", "Minimal Elegant", "pdf") == "My_Resume_Minimal_Elegant.pdf"


def test_an_export_failure_becomes_a_friendly_message(monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("disk full")
    monkeypatch.setattr(export_files, "build_pdf", broken)
    files = make_exports(make_resume(), "Classic ATS")
    assert files["pdf"] is None and "couldn't create the PDF" in files["errors"]["pdf"]
    assert files["docx"][:2] == b"PK"  # the other format still works


def open_builder():
    app = AppTest.from_file(APP_PATH, default_timeout=60)
    app.secrets["GEMINI_API_KEY"] = "test-key"
    app.session_state["profile"] = make_profile_v2()
    app.run()
    app.radio(key="page").set_value("Build Resume").run()
    return app


def test_download_buttons_appear_after_generation(monkeypatch):
    monkeypatch.setattr(ai_service, "generate_json", lambda **kw: json.dumps(ANSWER))
    app = open_builder()
    assert not any(b.key in ("resume_pdf", "resume_docx") for b in app.get("download_button"))
    next(b for b in app.button if "Generate Resume" in b.label).click().run()
    app.radio(key="template_picker").set_value("Creative Professional").run()
    keys = {b.proto.id for b in app.get("download_button")}
    assert any("resume_pdf" in k for k in keys) and any("resume_docx" in k for k in keys)
    assert not app.exception and not app.error
