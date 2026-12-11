"""Version History page (instant, no AI): save, restore and compare versions of your resume."""

from html import escape

import streamlit as st

from components.ui import need_profile, page_header, section
from services import activity
from services.versions import add_version, changed_sections, compare, make_version
from utils import app_state
from utils.session import get_profile, get_resume, save_profile, save_resume


def _restore(version_id):
    version = next((v for v in app_state.versions() if v["id"] == version_id), None)
    if not version:
        return
    # Keep the current state as a version first, so a restore can always be undone.
    current = make_version(get_profile(), get_resume(), "Before restoring " + version["label"])
    app_state.put(app_state.VERSIONS_KEY, add_version(app_state.versions(), current))
    save_profile(version["profile"])
    if version.get("resume"):
        save_resume(version["resume"])
    else:
        st.session_state.pop("generated_resume", None)
    from views.resume_builder import _load_into_form
    _load_into_form(version["profile"])
    activity.log("⏪", f"Restored '{version['label']}'")
    st.session_state["vh_message"] = f"Restored '{version['label']}'. Your previous state was saved as a version."


def _delete(version_id):
    app_state.put(app_state.VERSIONS_KEY, [v for v in app_state.versions() if v["id"] != version_id])


def render():
    page_header("Version History", "Every draft,", "Save snapshots of your details and resume, restore any of "
                "them, or compare two side by side.", highlight="safely kept")
    profile = need_profile("vh_go_builder")
    if profile is None:
        return
    message = st.session_state.pop("vh_message", None)
    if message:
        st.success(message)
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    c1.text_input("Name for a new version", key="vh_label", max_chars=80, placeholder="e.g. Before applying to Sample Corp")
    if c2.button("📌 Save current version", key="vh_save", width="stretch", type="primary"):
        version = make_version(get_profile(), get_resume(), st.session_state.get("vh_label", ""))
        app_state.put(app_state.VERSIONS_KEY, add_version(app_state.versions(), version))
        activity.log("📌", f"Saved version '{version['label']}'")
        st.success(f"Saved '{version['label']}'.")
    versions = app_state.versions()
    if not versions:
        st.info("No versions yet. Save one above, or with Save version on Build Resume.")
        return

    section("🗂️", f"{len(versions)} saved version(s)", "Newest first. Versions are kept for this visit and in "
            "Download My Data.")
    for v in versions:
        c1, c2, c3 = st.columns([5, 1.2, 1], vertical_alignment="center")
        kind = "AI resume + details" if v.get("resume") else "Details only"
        c1.markdown(f"**{escape(v['label'])}** · {escape(v['saved_at'])} · {kind}")
        c2.button("⏪ Restore", key=f"vh_restore_{v['id']}", on_click=_restore, args=(v["id"],), width="stretch")
        c3.button("🗑️", key=f"vh_delete_{v['id']}", on_click=_delete, args=(v["id"],), help="Delete")

    if len(versions) >= 2:
        section("🔍", "Compare two versions")
        labels = {v["id"]: f"{v['label']} ({v['saved_at']})" for v in versions}
        ids = list(labels)
        c1, c2 = st.columns(2)
        old_id = c1.selectbox("Older version", ids, index=1, key="vh_old", format_func=labels.get)
        new_id = c2.selectbox("Newer version", ids, index=0, key="vh_new", format_func=labels.get)
        old = next(v for v in versions if v["id"] == old_id)
        new = next(v for v in versions if v["id"] == new_id)
        result = compare(old, new)
        if result["same"]:
            st.info("These two versions have the same resume text.")
        else:
            sections = changed_sections(old, new)
            if sections:
                st.markdown("**Changed sections:** " + ", ".join(sections))
            rows = "".join(f'<div class="rz-diff-del">− {escape(line)}</div>' for line in result["removed"])
            rows += "".join(f'<div class="rz-diff-add">+ {escape(line)}</div>' for line in result["added"])
            st.markdown(f'<div class="rz-diff">{rows}</div>', unsafe_allow_html=True)
            st.caption(f"{len(result['removed'])} line(s) removed, {len(result['added'])} line(s) added.")
