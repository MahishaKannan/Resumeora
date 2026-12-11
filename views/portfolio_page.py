"""Portfolio page (instant, no AI): turn your profile into a website ready for GitHub Pages."""

import streamlit as st
import streamlit.components.v1 as components

from components.ui import need_profile, page_header, section
from services import activity
from services.portfolio import SECTIONS, THEMES, build_readme, build_zip, preview_html


def render():
    page_header("Portfolio Website", "Your own website,", "A responsive one-page site made from your details. "
                "Download it and publish free on GitHub Pages.", highlight="in one click")
    profile = need_profile("pf_go_builder")
    if profile is None:
        return
    c1, c2 = st.columns([1, 2])
    theme = c1.selectbox("Theme", list(THEMES), key="pf_theme")
    sections = c2.multiselect("Sections", SECTIONS, default=SECTIONS, key="pf_sections")
    st.caption("Your phone number is never put on the website. Review it before publishing: it will be public.")
    section("👀", "Preview", "This is exactly what visitors will see. Try it on a phone too after publishing.")
    components.html(preview_html(profile, theme, sections), height=720, scrolling=True)
    name = (profile["personal"]["name"] or "my").lower().replace(" ", "_")
    if st.download_button("⬇️ Download website (.zip)", data=build_zip(profile, theme, sections),
                          file_name=f"{name}_portfolio.zip", mime="application/zip", key="pf_zip",
                          type="primary", width="stretch"):
        activity.log("🌐", "Downloaded the portfolio website")
    with st.expander("🚀 How to publish on GitHub Pages (free)", expanded=False):
        st.markdown(build_readme(profile).split("## Publish free on GitHub Pages", 1)[1])
