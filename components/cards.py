"""Reusable purple feature card used on the Home page."""

import streamlit as st


def feature_card(title: str, description: str) -> None:
    """Show a purple card with a title and a short description.

    The look comes from the .card styles in assets/styles.css.
    """
    st.markdown(
        f"""
        <div class="card">
            <h3>{title}</h3>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
