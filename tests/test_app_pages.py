"""
Tests that run the whole app with Streamlit's built-in test tool (AppTest).

They check that every page opens without errors and that navigation works.
No browser, internet or API key is needed.
"""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

# Client upgrade: the menu grew from 5 to 16 pages (dashboard, AI tools, instant tools).
ALL_PAGES = ["Home", "Dashboard", "Build Resume", "Templates", "Cover Letter", "Skills", "ATS Review",
             "Interview Coach", "Career Messages", "Job Tracker", "Calendar", "Resume Checker", "Job Match",
             "Version History", "Portfolio", "About"]
ICONS = ["home", "space_dashboard", "description", "palette", "mail", "psychology", "fact_check",
         "record_voice_over", "forum", "work", "calendar_month", "spellcheck", "join_inner", "history",
         "language", "info"]


def start_app() -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    assert not app.exception
    return app


def test_sidebar_lists_all_sixteen_pages_with_icons():
    app = start_app()
    assert list(app.radio(key="page").options) == [
        f":material/{icon}: {page}" for icon, page in zip(ICONS, ALL_PAGES)
    ]


def test_every_page_opens_without_errors():
    app = start_app()
    for page in ALL_PAGES:
        app.radio(key="page").set_value(page).run()
        assert not app.exception, f"{page} raised an error"
        assert app.radio(key="page").value == page


def test_home_buttons_still_navigate():
    for label, target in [("Build My Resume", "Build Resume"), ("Create Cover Letter", "Cover Letter")]:
        app = start_app()
        button = next(b for b in app.button if b.label == label)
        button.click().run()
        assert app.radio(key="page").value == target
