"""
Session keys for everything beyond the profile and resume (client upgrade):
saved profiles, job tracker, calendar, versions, target job and cover letter.

collect_extras() gathers them for Download My Data; apply_extras() puts an
uploaded file's extras back. Nothing here is stored on a server: it lives in
the browser session until the tab closes, and in the user's own data file.
"""

import streamlit as st

from utils.session import get_one_page, get_theme, save_one_page, save_theme

SAVED_PROFILES_KEY = "rz_saved_profiles"
JOBS_KEY = "rz_jobs"
EVENTS_KEY = "rz_events"
VERSIONS_KEY = "rz_versions"
TARGET_JOB_KEY = "rz_target_job"
COVER_LETTER_KEY = "cover_letter"


def get(key: str, default=None):
    value = st.session_state.get(key)
    return default if value is None else value


def put(key: str, value) -> None:
    st.session_state[key] = value


def jobs() -> list[dict]:
    return list(get(JOBS_KEY, []))


def events() -> list[dict]:
    return list(get(EVENTS_KEY, []))


def versions() -> list[dict]:
    return list(get(VERSIONS_KEY, []))


def saved_profiles() -> dict:
    return dict(get(SAVED_PROFILES_KEY, {}))


def target_job() -> dict:
    job = get(TARGET_JOB_KEY, {}) or {}
    return {"title": job.get("title", ""), "company": job.get("company", ""), "description": job.get("description", "")}


def set_target_job(title: str = "", company: str = "", description: str = "") -> None:
    put(TARGET_JOB_KEY, {"title": title.strip(), "company": company.strip(), "description": description.strip()})
    for key, value in (("tj_title", title), ("tj_company", company), ("tj_description", description)):
        st.session_state[key] = value  # the target-job boxes on Build Resume show it straight away


def collect_extras() -> dict:
    extras = {"theme": get_theme(), "one_page": get_one_page()}
    for name, key in (("saved_profiles", SAVED_PROFILES_KEY), ("jobs", JOBS_KEY), ("events", EVENTS_KEY),
                      ("versions", VERSIONS_KEY), ("target_job", TARGET_JOB_KEY),
                      ("cover_letter", COVER_LETTER_KEY)):
        value = st.session_state.get(key)
        if value:
            extras[name] = value
    return extras


def apply_extras(extras: dict) -> None:
    if "theme" in extras:
        save_theme(extras["theme"])
    if "one_page" in extras:
        save_one_page(extras["one_page"])
    for name, key in (("saved_profiles", SAVED_PROFILES_KEY), ("jobs", JOBS_KEY), ("events", EVENTS_KEY),
                      ("versions", VERSIONS_KEY), ("cover_letter", COVER_LETTER_KEY)):
        if name in extras:
            put(key, extras[name])
    if "target_job" in extras:
        set_target_job(**extras["target_job"])
    if "cover_letter" in extras:
        for field, value in extras["cover_letter"].items():
            st.session_state[f"cl_{field}"] = value
