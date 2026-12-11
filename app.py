"""
Resumeora - AI-powered Resume and Cover Letter Generator.

This is the starting point of the app. Run it with:
    streamlit run app.py

It sets up the page, loads the design (CSS), draws the sidebar,
and shows whichever page the user picked.
"""

from pathlib import Path

import streamlit as st

from components.effects import render_effects
from components.sidebar import render_sidebar
from views import (
    about,
    ats_review,
    calendar_page,
    career_messages,
    cover_letter,
    dashboard,
    home,
    interview_coach,
    job_match,
    job_tracker,
    portfolio_page,
    resume_builder,
    resume_checker,
    skills_page,
    templates_page,
    version_history,
)

# Folder that contains this file, so paths work from any directory.
BASE_DIR = Path(__file__).parent

# CSS files, loaded in this order. Later files can build on earlier ones.
CSS_FILES = [
    "assets/css/tokens.css",      # colours, fonts, sizes
    "assets/css/base.css",        # background, headings, animations
    "assets/css/components.css",  # sidebar, cards, buttons, inputs
    "assets/styles.css",          # Home page and resume preview
    "assets/css/effects.css",     # interactive background and motion
    "assets/css/home.css",        # Home page (hero, steps, features, footer)
    "assets/css/builder.css",     # Build Resume: tabs, save/restore panel, link cards
    "assets/css/templates.css",   # the five resume templates and the template gallery
    "assets/css/pages.css",       # Cover Letter and About pages
    "assets/css/tools.css",       # dashboard and the tool pages (client upgrade)
    "assets/css/responsive.css",  # tablet and phone layouts (last, so it wins)
]


def load_css(file_paths: list[str]) -> None:
    """Read the CSS files and add them to the page as one <style> block."""
    css = "\n".join(
        (BASE_DIR / path).read_text(encoding="utf-8") for path in file_paths
    )
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# Each menu name is linked to the function that draws that page.
# The names must stay the same: buttons on other pages use them.
# Client upgrade: 5 pages became 16 (dashboard, AI tools and instant tools).
PAGE_RENDERERS = {
    "Home": home.render,
    "Dashboard": dashboard.render,
    "Build Resume": resume_builder.render,
    "Templates": templates_page.render,
    "Cover Letter": cover_letter.render,
    "Skills": skills_page.render,
    "ATS Review": ats_review.render,
    "Interview Coach": interview_coach.render,
    "Career Messages": career_messages.render,
    "Job Tracker": job_tracker.render,
    "Calendar": calendar_page.render,
    "Resume Checker": resume_checker.render,
    "Job Match": job_match.render,
    "Version History": version_history.render,
    "Portfolio": portfolio_page.render,
    "About": about.render,
}


st.set_page_config(
    page_title="Resumeora",
    page_icon="✨",
    layout="wide",
)

load_css(CSS_FILES)
render_effects()  # shared background effects, on every page

selected_page = render_sidebar(list(PAGE_RENDERERS.keys()))
PAGE_RENDERERS[selected_page]()
