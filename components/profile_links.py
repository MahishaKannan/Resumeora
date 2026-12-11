"""
Clickable profile link cards (GitHub, LinkedIn, LeetCode, portfolio, email).

They appear on Build Resume after the details are saved. Each card opens
the link in a new tab, or a new email for the email card. Resumeora does
not log in to or connect with any of these accounts.

Safety:
- a web link is only shown if it passes the https:// link rule;
- the email link (mailto:) is built here from the validated email;
- all text and links are escaped, and links open with
  rel="noopener noreferrer" so the other site can't control this tab.
"""

from html import escape
from urllib.parse import quote

import streamlit as st

from utils.validators import is_valid_email, is_valid_url

# (profile field, label, icon, site that the link must be on)
LINK_CARDS = [
    ("github", "GitHub", "🐙", "github.com"),
    ("linkedin", "LinkedIn", "💼", "linkedin.com"),
    ("leetcode", "LeetCode", "🧩", "leetcode.com"),
    ("portfolio", "Portfolio", "🌐", ""),
]


def build_link_cards(personal: dict) -> list[dict]:
    """Return the cards to show: [{label, icon, href, text}], safe links only."""
    cards = []
    for field, label, icon, domain in LINK_CARDS:
        url = personal.get(field, "")
        if url and is_valid_url(url, domain):
            cards.append({"label": label, "icon": icon, "href": url, "text": url.split("://", 1)[1]})
    email = personal.get("email", "")
    if email and is_valid_email(email):
        cards.append({"label": "Email", "icon": "✉️", "href": "mailto:" + quote(email, safe="@.+-_"),
                      "text": email})
    return cards


def render_profile_links(personal: dict) -> None:
    """Show the profile link cards as a row of glass cards."""
    cards = build_link_cards(personal)
    if not cards:
        return
    items = "".join(
        f'<a class="rz-link-card" href="{escape(card["href"], quote=True)}" '
        'target="_blank" rel="noopener noreferrer">'
        f'<span class="rz-link-icon">{card["icon"]}</span>'
        f'<span class="rz-link-text"><strong>{escape(card["label"])}</strong>'
        f'<small>{escape(card["text"])}</small></span></a>'
        for card in cards
    )
    st.markdown(f'<div class="rz-link-cards">{items}</div>', unsafe_allow_html=True)
