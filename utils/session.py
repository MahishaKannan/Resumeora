"""
Helpers for st.session_state, Streamlit's memory.

Streamlit re-runs the whole script after every click. Normal Python
variables are reset each time, but st.session_state keeps its values
until the browser tab is closed.

Two separate keys are used on purpose:
- "profile" holds what the user typed in the form.
- "generated_resume" holds the AI-assisted resume.
The AI result is never written into "profile".
"""

import streamlit as st

from utils.profile_model import (
    DEFAULT_STYLE,
    DEFAULT_TEMPLATE,
    DEFAULT_THEME,
    STYLE_NAMES,
    TEMPLATE_NAMES,
    THEME_NAMES,
)

PROFILE_KEY = "profile"
RESUME_KEY = "generated_resume"
TEMPLATE_KEY = "resume_template"   # chosen resume template (used from Phase 5)
STYLE_KEY = "resume_style"         # chosen writing style (used from Phase 4)
THEME_KEY = "resume_theme"         # chosen colour theme
ONE_PAGE_KEY = "resume_one_page"   # True = shrink text so the resume fits one page


def save_profile(profile: dict) -> None:
    """Store the submitted form data."""
    st.session_state[PROFILE_KEY] = profile


def get_profile() -> dict:
    """Return the saved form data, or an empty dict if nothing is saved yet."""
    return st.session_state.get(PROFILE_KEY, {})


def has_profile() -> bool:
    """Return True if the user has already saved the form."""
    return PROFILE_KEY in st.session_state


def save_resume(resume: dict) -> None:
    """Store the generated resume (separately from the form data)."""
    st.session_state[RESUME_KEY] = resume


def get_resume() -> dict:
    """Return the generated resume, or an empty dict if none exists yet."""
    return st.session_state.get(RESUME_KEY, {})


def clear_resume() -> None:
    """Remove the generated resume, e.g. after the form changes."""
    st.session_state.pop(RESUME_KEY, None)


def get_template() -> str:
    """Return the chosen resume template (Classic ATS if none chosen yet)."""
    value = st.session_state.get(TEMPLATE_KEY, DEFAULT_TEMPLATE)
    return value if value in TEMPLATE_NAMES else DEFAULT_TEMPLATE


def save_template(name: str) -> None:
    """Store the chosen template. Unknown names are ignored."""
    if name in TEMPLATE_NAMES:
        st.session_state[TEMPLATE_KEY] = name


def get_style() -> str:
    """Return the chosen writing style (Professional if none chosen yet)."""
    value = st.session_state.get(STYLE_KEY, DEFAULT_STYLE)
    return value if value in STYLE_NAMES else DEFAULT_STYLE


def save_style(name: str) -> None:
    """Store the chosen writing style. Unknown names are ignored."""
    if name in STYLE_NAMES:
        st.session_state[STYLE_KEY] = name


def get_theme() -> str:
    """Return the chosen colour theme ("Template colours" if none chosen yet)."""
    value = st.session_state.get(THEME_KEY, DEFAULT_THEME)
    return value if value in THEME_NAMES else DEFAULT_THEME


def save_theme(name: str) -> None:
    if name in THEME_NAMES:
        st.session_state[THEME_KEY] = name


def get_one_page() -> bool:
    return bool(st.session_state.get(ONE_PAGE_KEY, False))


def save_one_page(value: bool) -> None:
    st.session_state[ONE_PAGE_KEY] = bool(value)
