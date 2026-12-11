"""
Tests for the Phase 1b background effects.

They check that the effects layer is on every page, that it is safe
(no clicks caught, no user text, no internet use), and that the
readability and "reduce motion" safeguards are in place.
"""

import os
import re

from streamlit.testing.v1 import AppTest

from components.effects import EFFECTS_JS, EFFECTS_LAYER

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PATH = os.path.join(ROOT, "app.py")
EFFECTS_CSS = os.path.join(ROOT, "assets", "css", "effects.css")
PAGES = ["Home", "Build Resume", "Cover Letter", "Templates", "About"]


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def effects_layers(app: AppTest) -> list:
    """All st.html blocks on the page that contain the effects layer."""
    return [h for h in app.get("html") if 'class="rz-fx"' in h.proto.body]


def test_effects_layer_is_on_all_five_pages():
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    for page in PAGES:
        app.radio(key="page").set_value(page).run()
        assert not app.exception, f"{page} raised an error"
        assert len(effects_layers(app)) == 1, f"{page} is missing the effects layer"


def test_layer_has_all_shared_effects_and_is_hidden_from_screen_readers():
    assert 'aria-hidden="true"' in EFFECTS_LAYER
    for part in ["rz-aurora-1", "rz-aurora-2", "rz-orb-1", "rz-orb-2", "rz-orb-3",
                 "rz-particles-a", "rz-particles-b", "rz-trail-1", "rz-trail-2", "rz-glow"]:
        assert part in EFFECTS_LAYER
    assert EFFECTS_LAYER.count("rz-sparkle ") == 6


def test_layer_never_catches_clicks_and_sits_behind_content():
    css = read(EFFECTS_CSS)
    block = re.search(r"\.rz-fx \{(.*?)\}", css, re.S).group(1)
    assert "pointer-events: none" in block
    assert "z-index: -1" in block


def test_script_uses_no_internet_and_sets_up_once():
    js = EFFECTS_JS.read_text(encoding="utf-8")
    for banned in ["fetch(", "XMLHttpRequest", "http://", "https://", "sendBeacon", "WebSocket", "eval("]:
        assert banned not in js
    assert "__rzEffectsReady" in js       # Streamlit reruns do not add listeners twice
    assert "visibilitychange" in js       # pauses when the tab is hidden


def test_reduce_motion_and_readability_safeguards_exist():
    css = read(EFFECTS_CSS)
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert "@media (hover: none)" in css                       # touch gets press effects
    assert '[data-testid="stForm"]' in css                     # darker panel behind forms
    assert "html.rz-paused" in css                             # pause support
    # Only transform and opacity are animated: no keyframe changes blur
    for frames in re.findall(r"@keyframes [\w-]+ \{(.*?)\n\}", css, re.S):
        assert "filter" not in frames


def test_effects_css_is_loaded_before_responsive_rules():
    source = read(APP_PATH)
    assert '"assets/css/effects.css"' in source
    assert source.index("effects.css") < source.index("responsive.css")


def test_placeholder_pages_are_removed():
    for name in ["my_projects", "certificates", "research_work", "career_profiles"]:
        assert not os.path.exists(os.path.join(ROOT, "views", f"{name}.py"))
