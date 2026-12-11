"""
The interactive background shared by all five pages (Phase 1b).

render_effects() adds one invisible layer behind the page content:
aurora ribbons, gradient orbs, floating particles, sparkles, light
trails and a soft light spot. How they look and move is in
assets/css/effects.css. The small script in assets/js/effects.js only
moves the light spot and pauses the animation when the tab is hidden.

The layer never catches clicks and holds no user text.
"""

from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).parent.parent
EFFECTS_JS = BASE_DIR / "assets" / "js" / "effects.js"

# Every piece is an empty <div>; CSS draws and animates it.
EFFECTS_LAYER = (
    '<div class="rz-fx" aria-hidden="true">'
    '<div class="rz-aurora rz-aurora-1"></div>'
    '<div class="rz-aurora rz-aurora-2"></div>'
    '<div class="rz-orb rz-orb-1"></div>'
    '<div class="rz-orb rz-orb-2"></div>'
    '<div class="rz-orb rz-orb-3"></div>'
    '<div class="rz-particles rz-particles-a"></div>'
    '<div class="rz-particles rz-particles-b"></div>'
    + "".join(f'<div class="rz-sparkle rz-sparkle-{i}"></div>' for i in range(1, 7))
    + '<div class="rz-trail rz-trail-1"></div>'
    '<div class="rz-trail rz-trail-2"></div>'
    '<div class="rz-glow"></div>'
    "</div>"
)


def render_effects() -> None:
    """Add the background effects layer and its small script to the page."""
    script = EFFECTS_JS.read_text(encoding="utf-8")
    st.html(
        f"{EFFECTS_LAYER}<script>{script}</script>",
        unsafe_allow_javascript=True,
    )
