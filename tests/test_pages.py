"""
Phase 7 tests: the Cover Letter and About pages, and the five-page menu.
No browser, internet or API key is needed.
"""

import io
import os
import sys

from docx import Document
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import cover_letter as cl  # noqa: E402
from tests.sample_data import make_profile_v2  # noqa: E402

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

LETTER = {**cl.empty_letter(make_profile_v2()), "company": "Northwind Labs", "role": "Python Developer Intern",
          "manager": "Ms. Rao", "date": "10 December 2026", "company_location": "Bengaluru",
          "opening": "I am applying for the Python Developer Intern role at Northwind Labs.",
          "body": "I built Resumeora, an AI resume generator, with Python and Streamlit.\n\n"
                  "During my internship I worked with the Gemini API.",
          "closing": "Thank you for your time."}


def open_page(page, profile=None):
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    if profile is not None:
        app.session_state["profile"] = profile
    app.run()
    app.radio(key="page").set_value(page).run()
    assert not app.exception, app.exception
    return app


def markup(app):
    return "".join(m.value for m in app.markdown)


# ---------- Cover letter logic ----------

def test_new_letter_uses_saved_details():
    letter = cl.empty_letter(make_profile_v2())
    assert (letter["name"], letter["email"], letter["role"]) == ("Asha Kumar", "asha@example.com", "Python Developer")
    assert cl.empty_letter(None)["name"] == ""


def test_letter_validation():
    assert cl.validate_letter(LETTER) == []
    errors = cl.validate_letter({**LETTER, "company": "", "body": " ", "email": "not-an-email"})
    assert "Company name is required." in errors and "Main paragraph is required." in errors
    assert any("Email" in e for e in errors)
    assert any("too long" in e for e in cl.validate_letter({**LETTER, "body": "x" * 4001}))


def test_letter_parts():
    assert cl.greeting(LETTER) == "Dear Ms. Rao,"
    assert cl.greeting({**LETTER, "manager": ""}) == "Dear Hiring Manager,"
    assert len(cl.paragraphs(LETTER)) == 4  # a blank line starts a new paragraph
    assert cl.subject_line(LETTER) == "Application for Python Developer Intern"
    assert cl.word_count(LETTER) > 20


def test_letter_pdf_and_word_contain_the_users_own_words():
    pdf_text = " ".join(" ".join(p.extract_text() for p in PdfReader(io.BytesIO(cl.letter_pdf(LETTER))).pages).split())
    doc = Document(io.BytesIO(cl.letter_docx(LETTER)))
    docx_text = " ".join(p.text for p in doc.paragraphs)
    for text in ["Asha Kumar", "asha@example.com", "Northwind Labs", "Dear Ms. Rao,", "Sincerely,",
                 "I built Resumeora, an AI resume generator, with Python and Streamlit.",
                 "Application for Python Developer Intern"]:
        assert text in pdf_text and text in docx_text
    assert cl.letter_file_name(LETTER, "pdf") == "Asha_Kumar_Cover_Letter.pdf"


# ---------- Cover Letter page ----------

def test_cover_letter_page_explains_itself_and_ai_needs_saved_details():
    # Client upgrade: AI cover letters are now real; without saved details the AI panel says what to do.
    app = open_page("Cover Letter")
    html = markup(app)
    assert "Write for one job" in html and "Keep it short" in html
    assert "future feature" not in html
    assert not any("Write my letter" in b.label for b in app.button)  # no AI button without details
    assert any("Build Resume" in i.value for i in app.info)


def test_cover_letter_form_fills_from_profile_validates_and_downloads():
    app = open_page("Cover Letter", profile=make_profile_v2())
    assert app.text_input(key="cl_name").value == "Asha Kumar"
    assert app.text_input(key="cl_role").value == "Python Developer"
    submit = next(b for b in app.button if "Update My Letter" in b.label)
    submit.click().run()
    assert "Company name is required." in app.error[0].value
    assert not app.get("download_button")
    app.text_input(key="cl_company").input("Northwind Labs")
    app.text_area(key="cl_body").input("I built Resumeora with Python and Streamlit.")
    next(b for b in app.button if "Update My Letter" in b.label).click().run()
    assert not app.error
    html = markup(app)
    assert "Northwind Labs" in html and "Dear Hiring Manager," in html and "words:" in html
    assert len(app.get("download_button")) == 3  # PDF, Word and TXT
    assert app.session_state["cover_letter"]["company"] == "Northwind Labs"


def test_cover_letter_preview_escapes_html():
    app = open_page("Cover Letter", profile=make_profile_v2())
    app.text_input(key="cl_company").input("<b>Evil</b> Corp")
    app.text_area(key="cl_body").input("<script>alert(1)</script>")
    next(b for b in app.button if "Update My Letter" in b.label).click().run()
    html = markup(app)
    assert "<script>" not in html and "&lt;script&gt;" in html


# ---------- About page and navigation ----------

def test_about_page_explains_purpose_features_and_principles():
    html = markup(open_page("About"))
    for text in ["Why Resumeora exists", "What it does", "Five real templates", "PDF, Word and TXT",
                 "Cover letters", "Our principles", "not a guarantee", "How it works", "Built with",
                 "Wyntrix Innovations"]:
        assert text in html


def test_no_separate_section_pages_all_sections_stay_in_build_resume():
    # Client upgrade: 16 pages now, but resume sections still live inside Build Resume.
    app = open_page("Home")
    options = [o.split(": ", 1)[1] for o in app.radio(key="page").options]
    assert len(options) == 16
    for extra in ["Projects", "Certificates", "Research", "Profile"]:
        assert extra not in options


def test_home_feature_cards_are_all_ready_now():
    from views.home import FEATURES
    assert all(ready for *_, ready in FEATURES)  # test_home checks the page shows the same tags
