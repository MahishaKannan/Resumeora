"""
Home page (Phase 2): the landing page of Resumeora.

Sections, top to bottom:
  1. Hero: RESUMEORA wordmark, tagline, intro, Build My Resume and
     Explore Features buttons, animated illustration, glass shapes.
  2. How it works: three steps.
  3. Features: six glass cards (all ready since Phase 6).
  4. Honesty band: facts are never invented.
  5. Start cards: buttons to Build Resume and Cover Letter.
  6. Footer.

Looks: assets/css/home.css. Scroll reveal and smooth scrolling:
assets/js/home.js, added on this page only. All text here is fixed
text written by us, so no user input is placed in this HTML.
"""

from pathlib import Path

import streamlit as st

from components.ui import glass_card

BASE_DIR = Path(__file__).parent.parent
HERO_SVG = BASE_DIR / "assets" / "images" / "hero_illustration.svg"
HOME_JS = BASE_DIR / "assets" / "js" / "home.js"

STEPS = [
    ("Fill in your details",
     "Education, skills, projects and experience, in a guided form that checks your answers."),
    ("Choose a style and template",
     "Pick how your resume should sound and how it should look."),
    ("Preview and download",
     "See your resume before you use it, then download it when you are happy."),
]

# (icon, title, text, ready?)
FEATURES = [
    ("📝", "Guided resume form",
     "Personal details, education, skills, projects, experience and certifications, with friendly checks.", True),
    ("✨", "AI writing with Gemini",
     "Google Gemini turns your own notes into a polished summary and clear bullet points.", True),
    ("🛡️", "Facts protected",
     "Names, dates, scores and companies are copied exactly from your form.", True),
    ("🎭", "Two writing styles",
     "Professional for corporate roles, Impressive for startups and project showcases.", True),
    ("🎨", "Four real templates",
     "Classic ATS, Modern Professional, Minimal Elegant and Creative Professional.", True),
    ("📥", "PDF and Word downloads",
     "Your resume in the template you chose, with clickable links.", True),
]


def go_to(page_name: str) -> None:
    """Switch to another page.

    Used as a button callback (on_click). Streamlit runs callbacks
    before redrawing the page, so the sidebar menu shows the new page.
    """
    st.session_state.page = page_name


def _html(markup: str) -> None:
    """Show fixed HTML. Lines are joined so Markdown never reads it as code."""
    st.markdown(" ".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def _hero() -> None:
    with st.container(key="rz_hero"):
        # Floating glass shapes behind the hero (Home only)
        _html(
            '<div class="rz-shapes" aria-hidden="true">'
            '<div class="rz-shape rz-shape-1"></div>'
            '<div class="rz-shape rz-shape-2"></div>'
            '<div class="rz-shape rz-shape-3"></div></div>'
        )
        text_col, art_col = st.columns([1.15, 1], gap="large")
        with text_col:
            _html(
                '<span class="rz-hero-eyebrow">✦ AI resume builder</span>'
                '<div class="rz-wordmark">RESUMEORA</div>'
                '<div class="rz-tagline">Your Experience. Your Story.<br>Your Next Opportunity.</div>'
                '<div class="rz-hero-intro">Resumeora turns your real experience into a polished, '
                "professional resume with Google Gemini. It improves your wording, never your facts.</div>"
            )
            primary, secondary = st.columns(2)
            with primary:
                with st.container(key="rz_hero_cta"):
                    st.button(
                        "Build My Resume",
                        type="primary",
                        width="stretch",
                        on_click=go_to,
                        args=("Build Resume",),
                    )
            with secondary:
                _html('<a class="rz-explore" href="#rz-features">Explore Features <span class="rz-arrow">↓</span></a>')
            _html('<div class="rz-hero-note">No account needed · Nothing is saved after you close the app</div>')
        with art_col:
            _html(HERO_SVG.read_text(encoding="utf-8"))


def _how_it_works() -> None:
    steps = "".join(
        f'<div class="rz-glass rz-step"><span class="rz-step-num">{n}</span>'
        f"<h3>{title}</h3><p>{text}</p></div>"
        for n, (title, text) in enumerate(STEPS, start=1)
    )
    _html(
        '<div class="rz-section-head rz-reveal"><span class="rz-eyebrow">How it works</span>'
        "<h2>Three steps to a resume you are proud of</h2></div>"
        f'<div class="rz-steps rz-reveal">{steps}</div>'
    )


def _features() -> None:
    cards = "".join(
        f'<div class="rz-glass rz-feature"><div class="rz-icon">{icon}</div>'
        f"<h3>{title}</h3><p>{text}</p>"
        + ('<span class="rz-soon-tag rz-ready-tag">Ready</span>' if ready
           else '<span class="rz-soon-tag">Coming soon</span>')
        + "</div>"
        for icon, title, text, ready in FEATURES
    )
    _html(
        '<div id="rz-features" class="rz-section-head rz-reveal"><span class="rz-eyebrow">Features</span>'
        "<h2>Everything your resume needs</h2>"
        "<p>Every feature below works today, from the first field to the final download.</p></div>"
        f'<div class="rz-features rz-reveal">{cards}</div>'
    )


def _honesty_band() -> None:
    _html(
        '<div class="rz-honesty rz-reveal"><div class="rz-icon">🛡️</div><div>'
        "<h3>Your facts stay yours</h3>"
        "<p>Your name, contact details, dates, CGPA, college, companies, job titles, projects and "
        "skills are copied exactly from your form. Gemini only improves how your sentences read, "
        "and a fact checker removes any sentence with a number or tool you never entered.</p>"
        "</div></div>"
    )


def _start_cards() -> None:
    _html(
        '<div class="rz-section-head rz-reveal"><span class="rz-eyebrow">Get started</span>'
        "<h2>What would you like to create?</h2></div>"
    )
    col1, col2 = st.columns(2, gap="medium")
    with col1:
        glass_card("📄", "Resume Builder",
                   "Enter your details once and let Gemini write a polished resume from them.")
        st.button("Open Resume Builder", width="stretch", on_click=go_to, args=("Build Resume",))
    with col2:
        glass_card("✉️", "Cover Letter",
                   "Write a cover letter in your own words with your saved details, then download it as PDF or Word.")
        st.button("Create Cover Letter", width="stretch", on_click=go_to, args=("Cover Letter",))


def _footer() -> None:
    _html(
        '<div class="rz-footer"><span class="rz-footer-brand">RESUMEORA</span>'
        "<span>Built with Python, Streamlit and Google Gemini</span>"
        "<span>A Generative AI internship project · Wyntrix Innovations</span></div>"
    )


def _home_script() -> None:
    """Scroll reveal and smooth scrolling. Added on the Home page only."""
    script = HOME_JS.read_text(encoding="utf-8")
    st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)


def render() -> None:
    """Draw the Home page."""
    _hero()
    _how_it_works()
    _features()
    _honesty_band()
    _start_cards()
    _footer()
    _home_script()
