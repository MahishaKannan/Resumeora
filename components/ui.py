"""
Reusable building blocks for the Midnight Violet design.

Each function draws one styled piece of HTML. The styles live in
assets/css/components.css. Any text passed in is escaped, so user
input can never break the page or inject HTML.
"""

from html import escape

import streamlit as st


def page_header(eyebrow: str, title: str, subtitle: str = "", highlight: str = "") -> None:
    """Show a page heading: small label, large serif title, short description.

    `highlight` is an optional word or phrase shown after the title in
    an italic gradient, for example page_header(..., "My", highlight="Projects").
    """
    accent = f" <em>{escape(highlight)}</em>" if highlight else ""
    sub = f'<div class="rz-page-sub">{escape(subtitle)}</div>' if subtitle else ""
    st.markdown(
        f'<div class="rz-eyebrow">{escape(eyebrow)}</div>'
        f'<div class="rz-page-title">{escape(title)}{accent}</div>{sub}',
        unsafe_allow_html=True,
    )


def glass_card(icon: str, title: str, text: str) -> None:
    """Show a glass card with an icon, title and text. It lifts on hover."""
    st.markdown(
        f'<div class="rz-glass"><div class="rz-icon">{escape(icon)}</div>'
        f"<h3>{escape(title)}</h3><p>{escape(text)}</p></div>",
        unsafe_allow_html=True,
    )


def coming_soon(icon: str, title: str, text: str, features: list[str], phase: str) -> None:
    """Show a glass panel describing a section that is being built."""
    chips = "".join(f'<span class="rz-chip">{escape(f)}</span>' for f in features)
    st.markdown(
        f'<div class="rz-glass rz-soon"><div class="rz-icon">{escape(icon)}</div>'
        f'<div><h3>{escape(title)}<span class="rz-phase">{escape(phase)}</span></h3>'
        f"<p>{escape(text)}</p><div>{chips}</div></div></div>",
        unsafe_allow_html=True,
    )


def loader(text: str) -> str:
    """Return the HTML for the glowing AI loading animation (used in Phase 3)."""
    return (
        '<div class="rz-loader"><div class="rz-orbit"></div>'
        f'<div class="rz-loader-text">{escape(text)}</div></div>'
    )


AI_STEPS = [
    "Reading your details…",
    "Polishing your summary…",
    "Writing project highlights…",
    "Running fact checks…",
]


def ai_loader(style: str) -> str:
    """Return the HTML for the animated card shown while Gemini writes (Phase 4).

    The status lines fade from one to the next with CSS only. The bar is
    decorative and never claims a percentage. With "reduce motion" on,
    one still line is shown instead (see components.css).
    """
    steps = "".join(
        f'<span class="rz-ai-step" style="--i:{i}">{escape(text)}</span>'
        for i, text in enumerate(AI_STEPS)
    )
    return (
        '<div class="rz-ai-loader" role="status" aria-live="polite">'
        '<div class="rz-ai-halo"><div class="rz-orbit"></div></div>'
        '<div class="rz-ai-body">'
        f'<div class="rz-ai-title">Writing in the {escape(style)} style</div>'
        f'<div class="rz-ai-steps">{steps}'
        '<span class="rz-ai-still">Gemini is writing your resume…</span></div>'
        '<div class="rz-ai-bar"><span></span></div>'
        "</div></div>"
    )


# ---------- Shared helpers for the tool pages (client upgrade) ----------

def go_to(page: str) -> None:
    """Callback for buttons that open another page."""
    st.session_state["page"] = page


def go_button(label: str, page: str, key: str, **options) -> None:
    st.button(label, key=key, on_click=go_to, args=(page,), **options)


def need_profile(key: str):
    """Return the saved profile, or show a friendly note and a button to Build Resume."""
    from utils.profile_model import upgrade_profile
    from utils.session import get_profile, has_profile
    if has_profile():
        return upgrade_profile(get_profile())[0]
    st.info("This tool uses your saved details. Fill in Build Resume and click Save My Details first "
            "(or load the fictional sample profile there).")
    go_button("Go to Build Resume", "Build Resume", key=key)
    return None


def ai_unavailable(feature: str) -> bool:
    """True (and a note) when no Gemini key is set. The rest of the page keeps working."""
    from services import ai_service
    if ai_service.is_configured():
        return False
    st.info(f"{feature} uses Google Gemini. Add GEMINI_API_KEY to the .env file (copy .env.example to .env) "
            "and restart the app. The parts of this page that don't need AI still work.")
    return True


def usage_caption() -> None:
    from services import ai_service
    used, limit = ai_service.usage()
    st.caption(f"AI requests this visit: {used} of {limit}. Repeating the same request uses no extra quota.")


def score_card(score: int, label: str, note: str = "") -> None:
    """A big score with a ring, e.g. an ATS or match estimate. `note` says it's an estimate."""
    score = max(0, min(100, int(score)))
    colour = "#34D399" if score >= 70 else "#FBBF24" if score >= 45 else "#F87171"
    st.markdown(
        f'<div class="rz-score"><div class="rz-ring" style="--p:{score};--c:{colour}" role="img" '
        f'aria-label="{escape(label)} {score} out of 100"><span>{score}</span></div>'
        f'<div><div class="rz-score-label">{escape(label)}</div>'
        f'<div class="rz-score-note">{escape(note)}</div></div></div>',
        unsafe_allow_html=True,
    )


def stat_tiles(items: list[tuple[str, str, str]]) -> None:
    """A row of small stat tiles: (icon, value, label)."""
    tiles = "".join(f'<div class="rz-tile"><div class="rz-tile-icon">{escape(i)}</div>'
                    f'<div class="rz-tile-value">{escape(str(v))}</div><div class="rz-tile-label">{escape(l)}</div></div>'
                    for i, v, l in items)
    st.markdown(f'<div class="rz-tiles">{tiles}</div>', unsafe_allow_html=True)


def section(icon: str, title: str, text: str = "") -> None:
    st.markdown(f'<div class="form-section"><h3>{escape(icon)} {escape(title)}</h3>'
                f'{"<p>" + escape(text) + "</p>" if text else ""}</div>', unsafe_allow_html=True)
