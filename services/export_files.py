"""
Creates the resume downloads (PDF, Word and plain text) and their file names.

Export problems never crash the page: each format is built separately,
and a failure is returned as a friendly message, so the other format
can still be downloaded.
"""

import logging
import re

from services.docx_export import build_docx
from services.pdf_export import build_pdf, one_page_scale, pdf_pages
from services.report_export import resume_txt
from utils.profile_model import DEFAULT_THEME

logger = logging.getLogger(__name__)

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TXT_MIME = "text/plain"

EXPORT_ERRORS = {
    "pdf": "We couldn't create the PDF this time. Your resume is safe. "
           "Please try again, or use the Word download.",
    "docx": "We couldn't create the Word file this time. Your resume is safe. "
            "Please try again, or use the PDF download.",
    "txt": "We couldn't create the text file this time. Please try again.",
}


def export_file_name(name: str, template: str, extension: str) -> str:
    """A safe, readable file name, e.g. 'Asha_Kumar_Resume_Classic_ATS.pdf'."""
    def clean(text: str) -> str:
        text = re.sub(r"[^\w\s-]", "", str(text), flags=re.UNICODE)
        return re.sub(r"[\s-]+", "_", text).strip("_")
    person = clean(name)[:60] or "My"
    return f"{person}_Resume_{clean(template)}.{extension}"


def fit_scale(resume: dict, template: str, theme: str = DEFAULT_THEME, one_page: bool = False) -> float:
    """1.0 normally; with one-page fit, the scale that fits one A4 page (never below 0.8)."""
    if not one_page:
        return 1.0
    try:
        return one_page_scale(resume, template, theme)
    except Exception as error:  # noqa: BLE001 - fall back to normal size rather than fail
        # Only the error type is logged: a full message could contain resume text.
        logger.error("One-page fit failed: %s", type(error).__name__)
        return 1.0


def make_exports(resume: dict, template: str, theme: str = DEFAULT_THEME, one_page: bool = False,
                 scale: float | None = None) -> dict:
    """Return {"pdf", "docx", "txt": bytes or None, "scale", "pages", "errors": {format: message}}.

    The PDF and Word files use the same template, theme and text scale.
    """
    if scale is None:
        scale = fit_scale(resume, template, theme, one_page)
    result = {"pdf": None, "docx": None, "txt": None, "scale": scale, "pages": 0, "errors": {}}
    builders = [("pdf", lambda: build_pdf(resume, template, theme, scale)),
                ("docx", lambda: build_docx(resume, template, theme, scale)),
                ("txt", lambda: resume_txt(resume))]
    for fmt, builder in builders:
        try:
            result[fmt] = builder()
        except Exception as error:  # noqa: BLE001 - any export problem becomes a friendly message
            logger.error("Resume %s export failed: %s", fmt, type(error).__name__)  # no personal data in logs
            result["errors"][fmt] = EXPORT_ERRORS[fmt]
    if result["pdf"] and one_page:
        try:
            result["pages"] = pdf_pages(resume, template, theme, scale)
        except Exception:  # noqa: BLE001
            result["pages"] = 0
    return result
