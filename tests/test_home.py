"""
Tests for the Phase 2 Home page.

They check that every Home section is drawn, that all Home buttons
still navigate, that the Home-only script appears on Home and nowhere
else, and that the page stays readable without the script or with
"reduce motion" switched on.
"""

import os
import re

import pytest
from streamlit.testing.v1 import AppTest

from views.home import FEATURES, HERO_SVG, HOME_JS, STEPS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PATH = os.path.join(ROOT, "app.py")
HOME_CSS = os.path.join(ROOT, "assets", "css", "home.css")


def read(path) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def start_app() -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    assert not app.exception
    return app


def home_markup(app: AppTest) -> str:
    return " ".join(m.value for m in app.markdown)


def has_home_script(app: AppTest) -> bool:
    return any("__rzHomeReady" in h.proto.body for h in app.get("html"))


def test_home_shows_every_section():
    page = home_markup(start_app())
    for part in ['class="rz-wordmark">RESUMEORA', "Your Experience. Your Story.",
                 "Google Gemini", 'class="rz-explore"', 'class="rz-hero-art"',
                 'class="rz-shapes"', 'class="rz-steps', 'id="rz-features"',
                 'class="rz-honesty', 'class="rz-footer"']:
        assert part in page, f"missing: {part}"
    for title, _ in STEPS:
        assert title in page
    for _, title, _, _ in FEATURES:
        assert title in page


def test_feature_cards_are_honest_about_what_is_ready():
    page = home_markup(start_app())
    ready = sum(1 for f in FEATURES if f[3])
    assert page.count(">Ready<") == ready
    assert page.count(">Coming soon<") == len(FEATURES) - ready


@pytest.mark.parametrize("label, target", [
    ("Build My Resume", "Build Resume"),
    ("Open Resume Builder", "Build Resume"),
    ("Create Cover Letter", "Cover Letter"),
])
def test_every_home_button_navigates(label, target):
    app = start_app()
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception
    assert app.radio(key="page").value == target


def test_home_script_is_on_home_only():
    app = start_app()
    assert has_home_script(app)
    for page in ["Build Resume", "Cover Letter", "Templates", "About"]:
        app.radio(key="page").set_value(page).run()
        assert not has_home_script(app), f"Home script found on {page}"


def test_home_script_and_illustration_use_no_internet():
    js = HOME_JS.read_text(encoding="utf-8")
    for banned in ["fetch(", "XMLHttpRequest", "http://", "https://", "sendBeacon", "WebSocket", "eval("]:
        assert banned not in js
    svg = HERO_SVG.read_text(encoding="utf-8")
    assert "<script" not in svg
    assert not re.search(r'(href|src)="https?://', svg)


def test_sections_only_hide_when_the_script_runs_and_reduce_motion_shows_all():
    css = read(HOME_CSS)
    # Hidden-before-reveal rules always start with .rz-js (added by the script)
    for rule in re.findall(r"([^{}]*\.rz-reveal[^{}]*)\{[^}]*opacity:\s*0", css):
        assert ".rz-js" in rule
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "IntersectionObserver" in HOME_JS.read_text(encoding="utf-8")
