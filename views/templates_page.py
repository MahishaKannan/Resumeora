"""
Templates page: compare the five resume layouts and seven colour themes.

- Each card shows a live thumbnail of the layout in the chosen colour
  theme, filled with a FICTIONAL sample resume (never the user's data).
- "Use this template" saves the choice under resume_template, the same
  key that Build Resume, Download My Data and the downloads use.
- Below, the user's own resume (the AI version if generated, otherwise a
  draft made only from their saved details) is shown in the chosen design,
  with PDF, Word and text downloads.
"""

import streamlit as st

from components.design_picker import one_page_toggle, theme_picker
from components.download_panel import cached_exports, render_downloads
from components.resume_preview import render_resume_preview, resume_html
from components.ui import page_header
from services.resume_generator import draft_resume
from services.resume_templates import SAMPLE_RESUME, TEMPLATES
from utils.session import get_profile, get_resume, get_template, has_profile, save_template


def _go_to_builder() -> None:
    st.session_state["page"] = "Build Resume"


def _card(name: str, spec: dict, selected: bool, theme: str) -> None:
    with st.container(key=f"rz_tpl_{spec['key']}", border=False):
        st.markdown(f'<div class="rz-tpl-thumb" aria-hidden="true">{resume_html(SAMPLE_RESUME, name, theme)}</div>',
                    unsafe_allow_html=True)
        badge = '<span class="rz-tpl-selected">Selected</span>' if selected else ""
        chips = "".join(f'<span class="rz-chip">{f}</span>' for f in spec["features"])
        st.markdown(
            f'<div class="rz-tpl-card-title">{name}{badge}</div>'
            f'<div class="rz-tpl-card-text">{spec["tagline"]}</div>'
            f'<div class="rz-tpl-card-best"><strong>Best for:</strong> {spec["best_for"]}</div>'
            f"<div>{chips}</div>",
            unsafe_allow_html=True,
        )
        st.button("✓ Selected" if selected else "Use this template", key=f"use_{spec['key']}",
                  disabled=selected, width="stretch", on_click=save_template, args=(name,))


def your_resume() -> dict:
    """The generated resume, or a draft from the saved details, or {} if nothing is saved."""
    resume = get_resume()
    if resume:
        return resume
    return draft_resume(get_profile()) if has_profile() else {}


def render() -> None:
    """Draw the Templates page."""
    page_header(
        "Templates",
        "Five layouts, seven themes,",
        "Every template uses the same facts and links. Pick the layout and colours that suit the job. "
        "The thumbnails use a fictional sample resume.",
        highlight="one honest story",
    )
    col1, col2 = st.columns([2, 1], vertical_alignment="bottom")
    with col1:
        theme = theme_picker("tpl_theme_picker")
    with col2:
        one_page = one_page_toggle("tpl_one_page_toggle")

    current = get_template()
    st.session_state.setdefault("resume_template", current)  # visiting here counts as choosing (dashboard step)
    names = list(TEMPLATES)
    for start in range(0, len(names), 2):
        columns = st.columns(2, gap="large")
        for column, name in zip(columns, names[start:start + 2]):
            with column:
                _card(name, TEMPLATES[name], name == current, theme)

    st.markdown(
        f'<div class="form-section"><h3>👀 Your resume in {current}</h3>'
        "<p>Your generated resume (or a draft from your saved details) in the selected design.</p></div>",
        unsafe_allow_html=True,
    )
    resume = your_resume()
    if resume:
        if resume.get("draft"):
            st.caption("This is a draft made only from your own words. Generate with AI on Build Resume "
                       "for polished wording.")
        files = cached_exports(resume, current, theme, one_page)
        render_resume_preview(resume, current, theme, files["scale"])
        render_downloads(resume, current, key_prefix="templates", theme=theme, one_page=one_page, files=files)
    else:
        st.info("You haven't saved your details yet. Fill in Build Resume, then come back to see "
                "your resume in each template.")
        st.button("Go to Build Resume", on_click=_go_to_builder, key="tpl_go_builder")
