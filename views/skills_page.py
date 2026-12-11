"""Skills page: current skill analysis (instant) and AI skill-gap analysis with a learning roadmap."""

from html import escape

import streamlit as st

from components.report_downloads import render_report_downloads
from components.ui import ai_unavailable, need_profile, page_header, section, usage_caption
from services import activity, ai_service
from services.keywords import chips_html
from services.skills_ai import ai_skill_advice, analyse_current_skills, skills_report
from utils import app_state

ADVICE_KEY = "rz_skill_advice"


def render() -> None:
    page_header("Skills", "Know your skills,", "See what you have, what your target role needs and how to "
                "close the gap.", highlight="plan what's next")
    profile = need_profile("sk_go_builder")
    if profile is None:
        return
    current = analyse_current_skills(profile)
    section("🧰", "Your current skills", "From your saved details. Green ones are backed by a project or job.")
    for group, skills in current["groups"].items():
        chips = "".join(f'<span class="rz-kw {"rz-kw-ok" if s in current["shown"] else "rz-kw-plain"}">{escape(s)}</span>'
                        for s in skills)
        st.markdown(f"**{escape(group)}**<br>{chips}", unsafe_allow_html=True)
    if current["soft"]:
        st.markdown("**Soft skills**<br>" + chips_html(current["soft"], "rz-kw-plain"), unsafe_allow_html=True)
    if current["listed_only"]:
        st.caption("Listed but not shown in any project or job: " + ", ".join(current["listed_only"])
                   + ". Mention where you used them to make them believable.")

    section("🧭", "Skill gap and roadmap (AI)", f"For your target role: {profile['career']['target_role']}.")
    advice = st.session_state.get(ADVICE_KEY)
    if not ai_unavailable("Skill suggestions"):
        use_job = st.checkbox("Also use my target job description", key="sk_use_job",
                              value=bool(app_state.target_job()["description"]),
                              disabled=not app_state.target_job()["description"])
        if st.button("🧭 Analyse my skill gap", key="sk_go", type="primary", width="stretch"):
            with st.spinner("Gemini is comparing your skills with the role..."):
                try:
                    advice = ai_skill_advice(profile, app_state.target_job()["description"] if use_job else "")
                    st.session_state[ADVICE_KEY] = advice
                    activity.log("🧭", "Analysed the skill gap")
                except ai_service.AIServiceError as error:
                    st.error(str(error))
        usage_caption()
    if advice:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Skills the role usually needs**")
            st.markdown(chips_html(advice["have"], "rz-kw-ok") + chips_html(advice["missing"], "rz-kw-miss"),
                        unsafe_allow_html=True)
            st.caption("Green: you have it. Red: a gap.")
        with col2:
            st.markdown("**Suggested new skills** (to learn, not yours yet)")
            for item in advice["suggested"]:
                st.markdown(f'<span class="rz-kw rz-kw-new">{escape(item["name"])}</span> '
                            f'<span class="rz-prio">{escape(item["priority"])}</span> {escape(item["reason"])}',
                            unsafe_allow_html=True)
        st.markdown("**Learning roadmap**")
        for n, step in enumerate(advice["roadmap"], start=1):
            with st.expander(f"Step {n}: {step['title']} · about {step['weeks']} week(s)", expanded=n == 1):
                if step["skills"]:
                    st.markdown(chips_html(step["skills"], "rz-kw-new"), unsafe_allow_html=True)
                for activity_text in step["activities"]:
                    st.write(f"- {activity_text}")
        if advice["resources"]:
            st.markdown("**Kinds of resources to use**")
            for resource in advice["resources"]:
                st.write(f"- {resource}")
            st.caption("No links are generated, because AI can invent web addresses. Search for these by name.")
    render_report_downloads(skills_report(current, advice, profile["career"]["target_role"]), "sk_report")
