"""Download buttons for the finished resume (PDF, Word and plain text)."""

import json

import streamlit as st

from services.export_files import DOCX_MIME, PDF_MIME, TXT_MIME, export_file_name, make_exports
from utils.profile_model import DEFAULT_THEME


@st.cache_data(max_entries=24, show_spinner=False)
def _exports(resume_json: str, template: str, theme: str, one_page: bool) -> dict:
    """Build the files once per resume and design; later page redraws reuse them."""
    return make_exports(json.loads(resume_json), template, theme, one_page)


def cached_exports(resume: dict, template: str, theme: str = DEFAULT_THEME, one_page: bool = False) -> dict:
    return _exports(json.dumps(resume, sort_keys=True, ensure_ascii=False), template, theme, one_page)


def render_downloads(resume: dict, template: str, key_prefix: str = "resume", theme: str = DEFAULT_THEME,
                     one_page: bool = False, files: dict | None = None) -> dict:
    """Show 'Download PDF', 'Download Word' and 'Download Text' in the selected design.

    Returns the export result (with the one-page scale) so the caller can
    show a matching preview. Pass `files` to reuse exports already made.
    """
    files = files or cached_exports(resume, template, theme, one_page)
    theme_text = "" if theme == DEFAULT_THEME else f" in the <strong>{theme}</strong> theme"
    fit_text = ""
    if one_page:
        if files["pages"] == 1:
            fit_text = f" Fitted to one page (text at {round(files['scale'] * 100)}%)."
        elif files["pages"] > 1:
            fit_text = (f" Even at {round(files['scale'] * 100)}% text size this resume needs "
                        f"{files['pages']} pages, so nothing was cut. Shorten some bullets to fit one page.")
    st.markdown(
        '<div class="form-section"><h3>⬇️ Download your resume</h3>'
        f"<p>PDF and Word use the <strong>{template}</strong> template{theme_text}, with clickable links."
        f"{fit_text} The text file is plain and ATS-friendly for job portals. "
        "Please review the preview before you download.</p></div>",
        unsafe_allow_html=True,
    )
    name = resume.get("personal", {}).get("name", "")
    columns = st.columns(3)
    buttons = [("pdf", "📄 Download PDF", PDF_MIME), ("docx", "📝 Download Word (.docx)", DOCX_MIME),
               ("txt", "🧾 Download Text (.txt)", TXT_MIME)]
    for column, (fmt, label, mime) in zip(columns, buttons):
        with column:
            if files[fmt]:
                st.download_button(label, data=files[fmt], mime=mime,
                                   file_name=export_file_name(name, template, fmt),
                                   width="stretch", key=f"{key_prefix}_{fmt}")
            else:
                st.error(files["errors"][fmt])
    return files
