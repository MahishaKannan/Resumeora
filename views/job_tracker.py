"""Job Tracker page (instant, no AI): a pipeline board of your applications."""

from datetime import date, timedelta
from html import escape

import streamlit as st

from components.ui import go_to, page_header, section, stat_tiles
from services import activity
from services.job_tracker import (
    MAX_JOBS,
    STATUS_ICONS,
    STATUSES,
    by_status,
    follow_ups,
    jobs_csv,
    move,
    new_job,
    parse_date,
    stats,
    validate_job,
)
from utils import app_state

EDIT_KEY = "rz_job_editing"
FIELDS = ["company", "role", "status", "location", "url", "salary", "applied_on", "follow_up_on", "interview_on",
          "contact", "notes", "job_description"]


def _save_jobs(jobs):
    app_state.put(app_state.JOBS_KEY, jobs)


def _start_edit(job_id):
    st.session_state[EDIT_KEY] = job_id
    job = next((j for j in app_state.jobs() if j["id"] == job_id), new_job())
    for field in FIELDS:
        value = job.get(field, "")
        if field in ("applied_on", "follow_up_on", "interview_on"):
            value = parse_date(value)  # None (an empty date box) when there is no date
        st.session_state[f"jt_{field}"] = value


def _cancel():
    st.session_state.pop(EDIT_KEY, None)


def _move(job_id, status):
    _save_jobs(move(app_state.jobs(), job_id, status))
    activity.log(STATUS_ICONS[status], f"Moved a job to {status}")


def _delete(job_id):
    _save_jobs([j for j in app_state.jobs() if j["id"] != job_id])
    st.session_state.pop(EDIT_KEY, None)


def _target(job_id):
    job = next((j for j in app_state.jobs() if j["id"] == job_id), None)
    if job:
        app_state.set_target_job(job["role"], job["company"], job["job_description"])
        activity.log("🎯", f"Targeting {job['role']} at {job['company']}")
        go_to("Build Resume")


def _form():
    editing = st.session_state.get(EDIT_KEY)
    section("📝", "Edit job" if editing else "Add a job")
    c1, c2 = st.columns(2)
    c1.text_input("Company *", key="jt_company", max_chars=120)
    c2.text_input("Job title *", key="jt_role", max_chars=120)
    c1.selectbox("Status", STATUSES, key="jt_status")
    c2.text_input("Location", key="jt_location", max_chars=120)
    c1.text_input("Job link (https://)", key="jt_url", max_chars=500)
    c2.text_input("Salary or stipend (optional)", key="jt_salary", max_chars=80)
    d1, d2, d3 = st.columns(3)
    d1.date_input("Applied on", key="jt_applied_on", value=None, format="YYYY-MM-DD")
    d2.date_input("Follow up on", key="jt_follow_up_on", value=None, format="YYYY-MM-DD")
    d3.date_input("Interview on", key="jt_interview_on", value=None, format="YYYY-MM-DD")
    st.text_input("Contact person (optional)", key="jt_contact", max_chars=120)
    st.text_area("Notes", key="jt_notes", height=80, max_chars=1000)
    st.text_area("Job description (used by Target This Job)", key="jt_job_description", height=120, max_chars=8000)
    b1, b2 = st.columns(2)
    if b1.button("💾 Save job", key="jt_save", type="primary", width="stretch"):
        values = {f: st.session_state.get(f"jt_{f}") for f in FIELDS}
        for f in ("applied_on", "follow_up_on", "interview_on"):
            values[f] = values[f].isoformat() if values[f] else ""
        jobs = app_state.jobs()
        old = next((j for j in jobs if j["id"] == editing), None)
        job = new_job(**{**(old or {}), **values})
        errors = validate_job(job)
        if not editing and len(jobs) >= MAX_JOBS:
            errors.append(f"You can track up to {MAX_JOBS} jobs.")
        if errors:
            for e in errors:
                st.error(e)
        else:
            jobs = [job if j["id"] == job["id"] else j for j in jobs] if old else jobs + [job]
            _save_jobs(jobs)
            activity.log("💼", "Saved a job in the tracker")
            st.session_state.pop(EDIT_KEY, None)
            st.rerun()
    b2.button("Cancel", key="jt_cancel", on_click=_cancel, width="stretch")


def render():
    page_header("Job Tracker", "Every application,", "Track jobs from wishlist to offer, with follow-up reminders "
                "and CSV export. Saved in Download My Data.", highlight="in one place")
    jobs = app_state.jobs()
    counts = stats(jobs)
    stat_tiles([(STATUS_ICONS[s], counts[s], s) for s in STATUSES])

    due = follow_ups(jobs)
    for job in due["overdue"]:
        st.warning(f"⏰ Follow-up overdue: {job['role']} at {job['company']} (was due {job['follow_up_on']}).")
    for job in due["today"]:
        st.warning(f"📨 Follow up today: {job['role']} at {job['company']}.")
    for job in due["soon"]:
        st.info(f"📅 Follow up soon: {job['role']} at {job['company']} on {job['follow_up_on']}.")

    c1, c2 = st.columns(2)
    c1.button("➕ Add a job", key="jt_add", on_click=_start_edit, args=("",), width="stretch")
    if jobs:
        c2.download_button("⬇️ Export CSV", data=jobs_csv(jobs), file_name="resumeora_jobs.csv", mime="text/csv",
                           key="jt_csv", width="stretch")
    if EDIT_KEY in st.session_state:
        _form()

    if not jobs:
        st.info("No jobs yet. Click Add a job to start your pipeline.")
        return
    board = by_status(jobs)
    columns = st.columns(len(STATUSES))
    for column, status in zip(columns, STATUSES):
        with column:
            st.markdown(f'<div class="rz-col-head">{STATUS_ICONS[status]} {status} '
                        f'<span>{len(board[status])}</span></div>', unsafe_allow_html=True)
            for job in board[status]:
                with st.container(key=f"rz_job_{job['id']}", border=True):
                    meta = " · ".join(x for x in (job["location"], job["applied_on"] and f"applied {job['applied_on']}")
                                      if x)
                    st.markdown(f'<div class="rz-job-role">{escape(job["role"])}</div>'
                                f'<div class="rz-job-company">{escape(job["company"])}</div>'
                                f'<div class="rz-job-meta">{escape(meta)}</div>', unsafe_allow_html=True)
                    with st.popover("Actions", width="stretch"):
                        st.selectbox("Move to", STATUSES, index=STATUSES.index(job["status"]),
                                     key=f"jt_move_{job['id']}",
                                     on_change=lambda jid=job["id"]: _move(jid, st.session_state[f"jt_move_{jid}"]))
                        st.button("✏️ Edit", key=f"jt_edit_{job['id']}", on_click=_start_edit, args=(job["id"],),
                                  width="stretch")
                        st.button("🎯 Target This Job", key=f"jt_target_{job['id']}", on_click=_target,
                                  args=(job["id"],), width="stretch",
                                  help="Opens Build Resume with this job description ready for AI targeting.")
                        if job["url"]:
                            st.link_button("🔗 Open job link", job["url"], width="stretch")
                        st.button("🗑️ Delete", key=f"jt_delete_{job['id']}", on_click=_delete, args=(job["id"],),
                                  width="stretch")
    st.caption(f"Tip: add follow-up dates and they appear on the Calendar automatically. Today is "
               f"{date.today():%d %b %Y}; reminders show for the next {timedelta(days=7).days} days.")
