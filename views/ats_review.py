"""ATS and HR Review page: 15 instant checks, keyword highlighting and an AI review panel."""

from html import escape

import streamlit as st

from components.report_downloads import render_report_downloads
from components.ui import ai_unavailable, need_profile, page_header, score_card, section, usage_caption
from services import activity, ai_service
from services.ats_review import PASS, SKIP, WARN, ai_panel, ats_report, ats_score, run_checks
from services.keywords import chips_html, extract_keywords, highlight_html, keyword_match, resume_text
from services.resume_generator import draft_resume
from utils import app_state
from utils.session import get_resume, get_template

ICONS = {PASS: "✅", WARN: "⚠️", "fail": "❌", SKIP: "➖"}
PANEL_KEY = "rz_ats_panel"


def _fill_from_target() -> None:
    st.session_state["ats_jd"] = app_state.target_job()["description"]


def render() -> None:
    page_header("ATS and HR Review", "See your resume", "15 automatic checks, keyword matching against a job, "
                "and an AI review panel of three different reviewers.", highlight="through their eyes")
    profile = need_profile("ats_go_builder")
    if profile is None:
        return
    resume = get_resume() or draft_resume(profile)
    if not get_resume():
        st.caption("Reviewing a draft from your own words. Generate an AI resume on Build Resume to review that.")
    if app_state.target_job()["description"]:
        st.button("📋 Use my target job", key="ats_use_target", on_click=_fill_from_target)
    jd = st.text_area("Job description (optional, for keyword matching)", key="ats_jd", height=150, max_chars=8000)

    checks = run_checks(resume, get_template(), jd)
    score_card(ats_score(checks), "Estimated ATS readiness",
               "An estimate from 15 rule-based checks. Real ATS software differs; no score guarantees an interview.")
    rows = "".join(f'<tr><td>{ICONS[c["status"]]}</td><td><strong>{escape(c["name"])}</strong></td>'
                   f'<td>{escape(c["detail"])}</td><td>{escape(c["fix"]) if c["status"] != PASS else ""}</td></tr>'
                   for c in checks)
    st.markdown(f'<table class="rz-table"><thead><tr><th></th><th>Check</th><th>Result</th><th>How to improve</th>'
                f"</tr></thead><tbody>{rows}</tbody></table>", unsafe_allow_html=True)

    keyword_result = None
    if jd.strip():
        section("🔑", "Keywords from the job", "Green: in your resume. Amber: a related word. Red: missing.")
        keywords = extract_keywords(jd)
        text = resume_text(resume)
        keyword_result = keyword_match(text, keywords)
        st.markdown(f"**Estimated keyword match: {keyword_result['score']}%**", unsafe_allow_html=False)
        st.markdown(chips_html(keyword_result["matched"], "rz-kw-ok") + chips_html(keyword_result["partial"], "rz-kw-mid")
                    + chips_html(keyword_result["missing"], "rz-kw-miss"), unsafe_allow_html=True)
        with st.expander("Show the job description with highlights"):
            st.markdown(f'<div class="rz-highlight">{highlight_html(jd, keyword_result["matched"], keyword_result["partial"])}'
                        "</div>", unsafe_allow_html=True)
        st.caption("Only add a missing keyword if it is true for you.")

    section("👥", "AI review panel", "An ATS specialist, an HR recruiter and a hiring manager each review your "
            "resume. Their scores are AI estimates.")
    panel = st.session_state.get(PANEL_KEY)
    if not ai_unavailable("The review panel"):
        if st.button("👥 Ask the review panel", key="ats_panel_go", type="primary", width="stretch"):
            with st.spinner("Three reviewers are reading your resume..."):
                try:
                    panel = ai_panel(resume, profile, jd)
                    st.session_state[PANEL_KEY] = panel
                    activity.log("👥", "Got an AI review panel")
                except ai_service.AIServiceError as error:
                    st.error(str(error))
        usage_caption()
    if panel:
        columns = st.columns(3)
        for column, reviewer in zip(columns, panel["reviewers"]):
            with column:
                score_card(reviewer["score"], reviewer["role"], "AI estimate")
                st.write(reviewer["verdict"])
                for label, items in (("Strengths", reviewer["strengths"]), ("Concerns", reviewer["concerns"]),
                                     ("Suggestions", reviewer["suggestions"])):
                    if items:
                        st.markdown(f"**{label}**")
                        for item in items:
                            st.write(f"- {item}")
        if panel["removed"]:
            st.caption(f"{len(panel['removed'])} reviewer statement(s) were removed because they mentioned details "
                       "not in your resume.")
    render_report_downloads(ats_report(checks, keyword_result, panel, app_state.target_job()["title"]), "ats_report")
