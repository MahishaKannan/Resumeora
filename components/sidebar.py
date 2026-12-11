"""The sidebar: brand, page navigation menu and footer."""

import streamlit as st

# A Material icon for each page. Streamlit draws ":material/name:" as an icon.
PAGE_ICONS = {
    "Home": "home",
    "Dashboard": "space_dashboard",
    "Build Resume": "description",
    "Templates": "palette",
    "Cover Letter": "mail",
    "Skills": "psychology",
    "ATS Review": "fact_check",
    "Interview Coach": "record_voice_over",
    "Career Messages": "forum",
    "Job Tracker": "work",
    "Calendar": "calendar_month",
    "Resume Checker": "spellcheck",
    "Job Match": "join_inner",
    "Version History": "history",
    "Portfolio": "language",
    "About": "info",
}

# Small group labels drawn above the first page of each group (CSS in tools.css).
GROUPS = {"Home": "Start", "Build Resume": "Create", "Skills": "AI coach", "Job Tracker": "Instant tools",
          "About": "More"}


def _label_with_icon(page: str) -> str:
    """Show the page name with its icon. The stored value stays the plain name."""
    icon = PAGE_ICONS.get(page, "circle")
    return f":material/{icon}: {page}"


def render_sidebar(pages: list[str]) -> str:
    """Draw the sidebar and return the name of the selected page."""
    with st.sidebar:
        st.markdown(
            '<div class="rz-brand">'
            '<div class="rz-brand-mark">RESUMEORA</div>'
            '<div class="rz-brand-tag">Your Experience. Your Story.<br>Your Next Opportunity.</div>'
            "</div>",
            unsafe_allow_html=True,
        )
        st.write("")

        # key="page" stores the choice in st.session_state.page.
        # The Home page buttons change this same value, which is
        # how they move the user to another page.
        # format_func only changes what is SHOWN (icon + name).
        selected_page = st.radio(
            "Menu", pages, key="page", format_func=_label_with_icon
        )
        rules = "".join(
            f'[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type({pages.index(page) + 1})'
            f'{{margin-top:{8 if i else 0}px;padding-top:20px;}}'
            f'[data-testid="stSidebar"] [role="radiogroup"] > div:nth-of-type({pages.index(page) + 1})::before'
            f'{{content:"{label}";}}'
            for i, (page, label) in enumerate(GROUPS.items()) if page in pages)
        st.markdown(f"<style>{rules}</style>", unsafe_allow_html=True)

        st.write("")
        st.markdown(
            '<div class="rz-sidebar-foot">AI-powered career platform<br>'
            "Built with Python, Streamlit and Google Gemini</div>",
            unsafe_allow_html=True,
        )

    return selected_page
