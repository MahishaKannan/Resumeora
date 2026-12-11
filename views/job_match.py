"""Job Match page (instant, no AI): how well your profile matches a job description."""

import streamlit as st

from components.report_downloads import render_report_downloads
from components.ui import need_profile, page_header, score_card, section
from services import activity
from services.job_match import analyse_match, match_report
from services.keywords import chips_html
from utils import app_state


def _fill_from_target() -> None:
    job = app_state.target_job()
    st.session_state["jm_title"] = job["title"]
    st.session_state["jm_description"] = job["description"]


def render() -> None:
    page_header("Job Match", "How well do you", "Paste a job description to compare it with your saved details. "
                "Instant and private: no AI is used.", highlight="fit this job?")
    profile = need_profile("jm_go_builder")
    if profile is None:
        return
    if app_state.target_job()["description"]:
        st.button("📋 Use my target job", key="jm_use_target", on_click=_fill_from_target)
    st.text_input("Job title (optional)", key="jm_title", max_chars=120)
    st.text_area("Job description", key="jm_description", height=200, max_chars=8000,
                 placeholder="Paste the full job description, including the skills lists.")
    if st.button("🔍 Check my match", key="jm_run", type="primary", width="stretch"):
        text = st.session_state.get("jm_description", "")
        if len(text.split()) < 15:
            st.error("Please paste a longer job description (at least a few lines).")
            return
        st.session_state["jm_result"] = analyse_match(profile, text)
        activity.log("🎯", "Checked a job match")
    result = st.session_state.get("jm_result")
    if not result:
        return
    score_card(result["score"], f"Estimated match · {result['level']}",
               "An estimate from skill keywords (70% required, 30% nice-to-have). Not a hiring decision.")
    for line in result["explanation"]:
        st.write(line)
    col1, col2 = st.columns(2)
    with col1:
        section("✅", "Required skills")
        st.markdown(chips_html(result["have_required"], "rz-kw-ok") + chips_html(result["missing_required"], "rz-kw-miss")
                    or "No required skills recognised.", unsafe_allow_html=True)
    with col2:
        section("✨", "Nice-to-have skills")
        st.markdown(chips_html(result["have_nice"], "rz-kw-ok") + chips_html(result["missing_nice"], "rz-kw-miss")
                    or "No nice-to-have skills recognised.", unsafe_allow_html=True)
    st.caption("Green = in your details. Red = missing from your details.")
    section("🧭", "Recommendations")
    for tip in result["recommendations"]:
        st.write(f"- {tip}")
    render_report_downloads(match_report(result, st.session_state.get("jm_title", "")), "jm_report")
