"""
Regression tests for the Android Chrome resume-import bug (11 Dec 2026).

The bug: the import box only accepted files whose NAME ended in .pdf/.docx/.txt.
Android Chrome does not always pass on the real name or type (a picked file can
arrive as "msf:1000012345" or "application/octet-stream"), so Streamlit rejected
the file with a red (!) before Resumeora's own checks ran.

The fix: no name-based filter on the uploader; the file type is decided from the
file's CONTENTS (its signature bytes), with clear messages for wrong files.
All files are fictional (Arjun Mehta, example.com).
"""

import io
import os
import sys
import zipfile

import pytest
from streamlit.testing.v1 import AppTest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from services.resume_import import MAX_BYTES, ResumeImportError, detect_type, extract_text  # noqa: E402

APP_PATH = os.path.join(ROOT, "app.py")
RESUME_LINES = [
    "ARJUN MEHTA", "Junior Web Developer", "arjun.mehta@example.com | +91 90000 54321 | Chennai, India",
    "SUMMARY", "Computer science student who builds small web apps with Python and JavaScript.",
    "EDUCATION", "B.E. Computer Science, Sample Institute of Technology, 2026",
    "SKILLS", "Python, JavaScript, HTML, CSS, Flask, Git",
    "PROJECTS", "Recipe Finder - Flask, JavaScript", "Built a web app that searches recipes by ingredient.",
]
RESUME_TEXT = "\n".join(RESUME_LINES)


def make_pdf(lines=RESUME_LINES) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    y = 800
    for line in lines:
        pdf.drawString(60, y, line)
        y -= 16
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_docx() -> bytes:
    from docx import Document
    document = Document()
    for line in RESUME_LINES:
        document.add_paragraph(line)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# ---------- the file type comes from the contents, not the name ----------

@pytest.mark.parametrize("name", ["Mahi_FinalResume.pdf", "msf:1000012345", "document:1000000033",
                                  "Resume", "RESUME.PDF", "resume.pdf (1)", ""])
def test_pdf_is_recognised_whatever_the_phone_calls_it(name):
    assert detect_type(name, make_pdf()) == "pdf"
    assert "Arjun Mehta".upper() in extract_text(name, make_pdf()).upper()


def test_pdf_with_bytes_before_the_header_is_still_a_pdf():
    assert detect_type("x", b"\xef\xbb\xbf\n" + make_pdf()) == "pdf"


def test_docx_and_txt_without_extension_are_recognised():
    assert detect_type("msf:42", make_docx()) == "docx"
    assert "Recipe Finder" in extract_text("msf:42", make_docx())
    assert detect_type("msf:43", RESUME_TEXT.encode()) == "txt"
    assert "Recipe Finder" in extract_text("msf:43", RESUME_TEXT.encode())


@pytest.mark.parametrize("data, message", [
    (b"\xff\xd8\xff\xe0" + b"\x00" * 200, "photo or image"),
    (b"\x89PNG\r\n\x1a\n" + b"\x00" * 200, "photo or image"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 200, "Old Word (.doc)"),
    (b"\x00\x01\x02\x03binary", "PDF, Word (.docx) or text"),
])
def test_wrong_files_get_a_clear_message(data, message):
    with pytest.raises(ResumeImportError, match=message.replace("(", r"\(").replace(")", r"\)")):
        extract_text("resume.pdf", data)


def test_a_zip_that_is_not_a_word_file_is_refused():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("notes.txt", "hello")
    with pytest.raises(ResumeImportError, match="not a Word"):
        extract_text("resume.docx", buffer.getvalue())


def test_existing_limits_are_unchanged():
    with pytest.raises(ResumeImportError, match="larger than 2 MB"):
        extract_text("resume.pdf", b"%PDF-1.4" + b"0" * MAX_BYTES)
    with pytest.raises(ResumeImportError, match="empty"):
        extract_text("resume.pdf", b"")
    with pytest.raises(ResumeImportError, match="almost no text"):
        extract_text("blank.pdf", make_pdf(lines=[]))


# ---------- whole app (AppTest): the uploader no longer filters by name ----------

@pytest.fixture
def builder(monkeypatch):
    import services.ai_service  # noqa: F401  (loads .env first, then the key is hidden)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.secrets = {"_tests_run_without_a_gemini_key": True}
    app.run()
    app.radio(key="page").set_value("Build Resume").run()
    return app


def test_uploaders_have_no_name_based_type_filter(builder):
    for key in ("import_resume_file", "upload_my_data"):
        assert not list(builder.file_uploader(key=key).allowed_type)


@pytest.mark.parametrize("name, mime", [("Mahi_FinalResume.pdf", "application/pdf"),
                                        ("msf:1000012345", "application/octet-stream")])
def test_android_style_pdf_upload_fills_the_form(builder, name, mime):
    builder.file_uploader(key="import_resume_file").set_value((name, make_pdf(), mime)).run()
    assert not builder.exception
    assert builder.text_input(key="name").value.lower() == "arjun mehta"


def test_wrong_file_shows_a_message_and_changes_nothing(builder):
    builder.file_uploader(key="import_resume_file").set_value(("photo", b"\xff\xd8\xff" + b"\x00" * 300,
                                                               "image/jpeg")).run()
    assert not builder.exception
    assert any("photo or image" in e.value for e in builder.error)
    assert builder.text_input(key="name").value == ""


def test_pasted_text_import_works_without_any_upload(builder):
    builder.text_area(key="import_resume_text").set_value(RESUME_TEXT)
    builder.button(key="import_pasted_text").click().run()
    assert not builder.exception
    assert builder.text_input(key="name").value.lower() == "arjun mehta"
