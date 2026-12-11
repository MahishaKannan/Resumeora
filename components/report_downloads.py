"""PDF, Word and TXT download buttons for any report (skills, ATS, interview, job match...)."""

import streamlit as st

from services.export_files import DOCX_MIME, PDF_MIME, TXT_MIME
from services.report_export import report_docx, report_file_name, report_pdf, report_txt


def render_report_downloads(report: dict, key_prefix: str) -> None:
    """Three download buttons for one report. A failed format shows a friendly message."""
    columns = st.columns(3)
    formats = [("pdf", "📄 PDF report", PDF_MIME, report_pdf), ("docx", "📝 Word report", DOCX_MIME, report_docx),
               ("txt", "🧾 Text report", TXT_MIME, report_txt)]
    for column, (fmt, label, mime, builder) in zip(columns, formats):
        with column:
            try:
                data = builder(report)
            except Exception:  # noqa: BLE001 - never crash the page because of a download
                st.error(f"We couldn't create the {fmt.upper()} file this time. Please try again.")
                continue
            st.download_button(label, data=data, mime=mime, file_name=report_file_name(report["title"], fmt),
                               width="stretch", key=f"{key_prefix}_{fmt}")
