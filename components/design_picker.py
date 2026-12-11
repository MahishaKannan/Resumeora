"""
Template, colour theme and one-page fit pickers.

The choices are stored under resume_template, resume_theme and
resume_one_page, so the Build Resume page, the Templates page and the
downloads always agree. Widget keys are re-seeded from those saved values
on every run, because Streamlit forgets a widget's key when the widget is
not on the current page.
"""

import streamlit as st

from utils.profile_model import TEMPLATE_NAMES, THEME_NAMES
from utils.session import get_one_page, get_template, get_theme, save_one_page, save_template, save_theme


def template_picker(key: str = "template_picker") -> str:
    """Pick one of the five layouts. The choice is stored under resume_template."""
    st.session_state[key] = get_template()  # always show the saved choice
    st.radio("Resume template", TEMPLATE_NAMES, key=key, horizontal=True,
             on_change=lambda: save_template(st.session_state[key]),
             help="Changes the layout only. Your content stays the same. "
                  "The PDF and Word downloads use the same template.")
    return get_template()


def theme_picker(key: str = "theme_picker") -> str:
    st.session_state[key] = get_theme()
    st.selectbox("Colour theme", THEME_NAMES, key=key,
                 on_change=lambda: save_theme(st.session_state[key]),
                 help="Seven colour themes. 'Template colours' keeps the layout's own colours. "
                      "Themes change colours only, so the resume stays ATS-friendly.")
    return get_theme()


def one_page_toggle(key: str = "one_page_toggle") -> bool:
    st.session_state[key] = get_one_page()
    st.toggle("Smart one-page fit", key=key, on_change=lambda: save_one_page(st.session_state[key]),
              help="Shrinks the text (down to 80%) until the PDF fits on one A4 page. "
                   "The Word file and the preview use the same size. Nothing is ever cut.")
    return get_one_page()


def design_picker(prefix: str = "") -> tuple[str, str, bool]:
    """All three pickers together. Returns (template, theme, one_page)."""
    template = template_picker(f"{prefix}template_picker")
    col1, col2 = st.columns([2, 1], vertical_alignment="bottom")
    with col1:
        theme = theme_picker(f"{prefix}theme_picker")
    with col2:
        one_page = one_page_toggle(f"{prefix}one_page_toggle")
    return template, theme, one_page
