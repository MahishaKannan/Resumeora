"""Recent activity for the dashboard: a short list kept for this visit only."""

from datetime import datetime

import streamlit as st

ACTIVITY_KEY = "rz_activity"
MAX_ITEMS = 15


def log(icon: str, text: str) -> None:
    """Add one line, newest first. Never put personal details or secrets in `text`."""
    items = st.session_state.get(ACTIVITY_KEY, [])
    items.insert(0, {"icon": icon, "text": str(text)[:120], "at": datetime.now().strftime("%H:%M")})
    st.session_state[ACTIVITY_KEY] = items[:MAX_ITEMS]


def recent() -> list[dict]:
    return list(st.session_state.get(ACTIVITY_KEY, []))
