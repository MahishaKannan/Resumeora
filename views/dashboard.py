"""Dashboard: your progress, profile completion, quick access to every tool and recent activity."""

from html import escape

import streamlit as st

from components.ui import go_button, page_header, section, stat_tiles
from services import activity, ai_service
from services.calendar_service import all_events, upcoming
from services.job_tracker import follow_ups, stats
from services.profile_strength import profile_strength, section_completion
from utils import app_state
from utils.session import get_profile, get_resume, get_template, has_profile

QUICK = [("📝", "Build Resume", "Edit details, AI resume"), ("🎨", "Templates", "5 layouts, 7 themes"),
         ("✉️", "Cover Letter", "AI or your own words"), ("🧭", "Skills", "Gap analysis, roadmap"),
         ("🛡️", "ATS Review", "15 checks + AI panel"), ("🎤", "Interview Coach", "STAR practice"),
         ("💬", "Career Messages", "LinkedIn and emails"), ("💼", "Job Tracker", "Pipeline board"),
         ("📅", "Calendar", "Interviews, .ics"), ("✅", "Resume Checker", "Grade every bullet"),
         ("🎯", "Job Match", "Match estimate"), ("🕘", "Version History", "Save and compare"),
         ("🌐", "Portfolio", "Website for GitHub Pages")]


def _steps() -> list[tuple[str, bool, str]]:
    resume = get_resume()
    jobs = app_state.jobs()
    return [
        ("Save your details", has_profile(), "Build Resume"),
        ("Generate your AI resume", bool(resume), "Build Resume"),
        ("Choose a template", "resume_template" in st.session_state, "Templates"),
        ("Check it for ATS", "rz_ats_panel" in st.session_state or bool(st.session_state.get("ats_jd")), "ATS Review"),
        ("Write a cover letter", bool(st.session_state.get(app_state.COVER_LETTER_KEY)), "Cover Letter"),
        ("Track an application", any(j["status"] != "Wishlist" for j in jobs), "Job Tracker"),
    ]


def render() -> None:
    page_header("Dashboard", "Your career,", "Progress, quick access to every tool and what you did recently.",
                highlight="at a glance")
    profile = get_profile()
    steps = _steps()
    done = sum(ok for _, ok, _ in steps)
    section("🚀", f"Progress: {done} of {len(steps)} steps")
    items = "".join(f'<li class="{"rz-step-done" if ok else ""}"><span>{"✓" if ok else n}</span>{escape(label)}</li>'
                    for n, (label, ok, _) in enumerate(steps, start=1))
    st.markdown(f'<ol class="rz-steps-track">{items}</ol>', unsafe_allow_html=True)
    next_step = next(((label, page) for label, ok, page in steps if not ok), None)
    if next_step:
        go_button(f"Next: {next_step[0]} →", next_step[1], key="dash_next", type="primary")

    col1, col2 = st.columns(2, gap="large")
    with col1:
        strength = profile_strength(profile)
        section("💪", f"Profile completion: {strength['score']}%", strength["level"])
        for name, value in section_completion(profile).items():
            st.progress(value / 100, text=f"{name}: {value}%")
    with col2:
        resume = get_resume()
        section("📄", "Resume progress")
        if resume:
            target = resume.get("target_job")
            st.markdown(f"✅ AI resume ready · **{resume.get('style', 'Professional')}** style · "
                        f"**{get_template()}** template")
            if target:
                st.markdown(f"🎯 Targeted at {escape(target['title'] or 'a job')} · keyword match "
                            f"{target['keyword_score']}% (estimate)")
            if resume.get("edited"):
                st.markdown("✏️ You edited the AI text")
        elif has_profile():
            st.markdown("Details saved. Next, generate your AI resume.")
        else:
            st.markdown("Start by filling in your details, importing a resume or loading the sample profile.")
        st.markdown(f"🕘 {len(app_state.versions())} saved version(s) · 🗂️ {len(app_state.saved_profiles())} saved profile(s)")
        used, limit = ai_service.usage()
        st.markdown(f"✨ AI requests this visit: {used} of {limit}" if ai_service.is_configured()
                    else "✨ AI is off (no Gemini key). Every tool marked instant still works.")

    jobs = app_state.jobs()
    counts = stats(jobs)
    events = all_events(app_state.events(), jobs)
    stat_tiles([("💼", counts["Total"], "Jobs tracked"), ("📨", counts["Applied"], "Applied"),
                ("🗣️", counts["Interview"], "Interviews"), ("🎉", counts["Offer"], "Offers"),
                ("📅", len(upcoming(events)), "Events in 14 days")])
    due = follow_ups(jobs)
    for job in due["overdue"] + due["today"]:
        st.warning(f"⏰ Follow up: {job['role']} at {job['company']} ({job['follow_up_on']}).")

    section("⚡", "Quick access")
    columns = st.columns(4)
    for n, (icon, page, text) in enumerate(QUICK):
        with columns[n % 4]:
            go_button(f"{icon} {page}", page, key=f"dash_go_{n}", width="stretch", help=text)

    section("🕒", "Recent activity", "This visit only.")
    recent = activity.recent()
    if recent:
        st.markdown("".join(f'<div class="rz-activity"><span>{escape(a["icon"])}</span>{escape(a["text"])}'
                            f'<em>{escape(a["at"])}</em></div>' for a in recent), unsafe_allow_html=True)
    else:
        st.caption("Nothing yet. Your actions in this visit will appear here.")
