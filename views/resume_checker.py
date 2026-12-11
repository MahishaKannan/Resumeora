"""Resume Checker page (instant, no AI): grade every bullet, find weak ones, action verb bank."""

from html import escape

import streamlit as st

from components.report_downloads import render_report_downloads
from components.ui import need_profile, page_header, score_card, section
from services.resume_checker import ACTION_VERBS, check_resume, checker_report, grade_bullet
from services.resume_generator import draft_resume
from utils.session import get_resume


def _bullet_card(item: dict) -> str:
    issues = "".join(f"<li>{escape(i)}</li>" for i in item["issues"]) or "<li>Clear and strong.</li>"
    tips = "".join(f"<li>{escape(t)}</li>" for t in item["tips"][:3])
    return (f'<div class="rz-bullet rz-grade-{item["grade"]}"><div class="rz-bullet-grade">{item["grade"]}</div>'
            f'<div><div class="rz-bullet-where">{escape(item.get("where", ""))} · clarity {item["clarity"]}/50 · '
            f'impact {item["impact"]}/50</div><div class="rz-bullet-text">{escape(item["text"])}</div>'
            f'<ul class="rz-bullet-issues">{issues}</ul>{"<ul class=rz-bullet-tips>" + tips + "</ul>" if tips else ""}'
            "</div></div>")


def render() -> None:
    page_header("Resume Checker", "Grade every", "Each bullet gets a clarity and impact score from A to F. "
                "Instant and private: no AI is used.", highlight="bullet point")
    profile = need_profile("rc_go_builder")
    if profile is None:
        return
    resume = get_resume() or draft_resume(profile)
    st.caption("Checking your AI resume." if get_resume() else "Checking a draft made from your own words "
               "(generate an AI resume on Build Resume to check that instead).")
    result = check_resume(resume)
    if not result["bullets"]:
        st.info("No bullet points yet. Add descriptions to your projects or experience on Build Resume.")
    else:
        score_card(result["average"], f"Overall grade {result['grade']}",
                   f"{len(result['bullets'])} bullets checked · {len(result['weak'])} need work. Rule-based estimate.")
        only_weak = st.toggle("Show only bullets that need work", key="rc_only_weak")
        items = result["weak"] if only_weak else result["bullets"]
        st.markdown("".join(_bullet_card(i) for i in items) or "All bullets look good.", unsafe_allow_html=True)

    section("🧪", "Try a bullet", "Type any bullet to grade it instantly.")
    text = st.text_input("Bullet to test", key="rc_try", max_chars=400,
                         placeholder="e.g. Built a Streamlit dashboard that shows monthly sales by region")
    if text.strip():
        st.markdown(_bullet_card({**grade_bullet(text), "where": "Your test bullet"}), unsafe_allow_html=True)

    section("📚", "Action verb bank", "Start bullets with a verb that says exactly what you did.")
    columns = st.columns(3)
    for n, (group, verbs) in enumerate(ACTION_VERBS.items()):
        with columns[n % 3]:
            st.markdown(f"**{group}**<br>" + ", ".join(verbs), unsafe_allow_html=True)
    if result["bullets"]:
        render_report_downloads(checker_report(result), "rc_report")
