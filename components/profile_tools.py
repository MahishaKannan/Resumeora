"""
The toolbar at the top of Build Resume:
- Save and restore: Download My Data / Upload My Data (everything in one file).
- Import a resume: PDF, Word or text, read by rules or (optionally) Gemini.
- Load sample profile: a fictional example to explore the app.
- Saved profiles: keep several named versions of your details (for example
  one for data roles and one for web roles) and open them again.

Everything that changes the form runs in a Streamlit callback, because
callbacks run before the page is drawn, so the form shows the new values.
"""

import streamlit as st

from services import activity, ai_service
from services.resume_import import ResumeImportError, ai_parse, extract_text, parse_text
from utils import app_state
from utils.data_io import DOWNLOAD_FILE_NAME, DataImportError, export_data, import_all
from utils.profile_model import upgrade_profile
from utils.sample_profile import sample_profile
from utils.session import (
    clear_resume,
    get_profile,
    get_style,
    get_template,
    has_profile,
    save_profile,
    save_style,
    save_template,
)

MESSAGE_KEY = "rz_upload_message"
MAX_PROFILE_NAME = 40


def _message(kind: str, text: str, notes=None) -> None:
    st.session_state[MESSAGE_KEY] = (kind, text, list(notes or []))


def _on_upload(load_into_form) -> None:
    uploaded = st.session_state.get("upload_my_data")
    if uploaded is None:
        return
    try:
        profile, choices, extras, notes = import_all(uploaded.getvalue())
    except DataImportError as error:
        _message("error", str(error))
        return
    save_profile(profile)
    save_template(choices["resume_template"])
    save_style(choices["resume_style"])
    app_state.apply_extras(extras)
    clear_resume()  # an old AI resume would not match the uploaded details
    load_into_form(profile)
    activity.log("📂", "Loaded your saved data file")
    _message("ok", "Your saved details were loaded into the form.", notes)


def _on_import(load_into_form) -> None:
    uploaded = st.session_state.get("import_resume_file")
    if uploaded is None:
        return
    use_ai = st.session_state.get("import_with_ai", False) and ai_service.is_configured()
    try:
        text = extract_text(uploaded.name, uploaded.getvalue())
        notes = []
        if use_ai:
            try:
                profile, notes = ai_parse(text)
            except ai_service.AIServiceError as error:
                profile, notes = parse_text(text)
                notes = [f"Gemini couldn't read it ({error}) so the instant reader was used."] + notes
        else:
            profile, notes = parse_text(text)
    except ResumeImportError as error:
        _message("error", str(error))
        return
    load_into_form(profile)
    activity.log("📥", "Imported details from a resume file")
    _message("ok", "Your resume was imported into the form below. Check every tab, then click "
                   "Save My Details.", notes)


def _on_sample(load_into_form) -> None:
    load_into_form(sample_profile())
    activity.log("🧪", "Loaded the fictional sample profile")
    _message("ok", "A fictional sample profile (Riya Sharma) was loaded. Click Save My Details to use it, "
                   "or replace it with your own details.")


def _on_save_named() -> None:
    name = " ".join(str(st.session_state.get("profile_name", "")).split())[:MAX_PROFILE_NAME]
    if not name:
        _message("error", "Type a name for this profile first, for example 'Data roles'.")
        return
    if not has_profile():
        _message("error", "Save your details first, then save them as a named profile.")
        return
    profiles = app_state.saved_profiles()
    if name not in profiles and len(profiles) >= 10:
        _message("error", "You can keep up to 10 saved profiles. Delete one first.")
        return
    profiles[name] = upgrade_profile(get_profile())[0]
    app_state.put(app_state.SAVED_PROFILES_KEY, profiles)
    activity.log("🗂️", f"Saved profile '{name}'")
    _message("ok", f"Saved as '{name}'. Open it again any time from Saved profiles.")


def _on_open_named(load_into_form) -> None:
    name = st.session_state.get("open_profile_pick")
    profile = app_state.saved_profiles().get(name)
    if not profile:
        return
    save_profile(profile)
    clear_resume()
    load_into_form(profile)
    activity.log("🗂️", f"Opened profile '{name}'")
    _message("ok", f"Opened '{name}'.")


def _on_delete_named() -> None:
    name = st.session_state.get("open_profile_pick")
    profiles = app_state.saved_profiles()
    if profiles.pop(name, None) is not None:
        app_state.put(app_state.SAVED_PROFILES_KEY, profiles)
        _message("ok", f"Deleted the saved profile '{name}'. Your current details are unchanged.")


def render_toolbar(load_into_form) -> None:
    with st.container(key="rz_data_panel"):
        st.markdown(
            '<div class="rz-data-title">💾 Save, restore and import</div>'
            '<div class="rz-data-text">Keep everything as one file on your computer and load it next time, '
            "import an existing resume, or try the fictional sample. Your API key is never included.</div>",
            unsafe_allow_html=True,
        )
        tab_data, tab_import, tab_profiles = st.tabs(["⬇️ My data file", "📥 Import a resume", "🗂️ Saved profiles"])
        with tab_data:
            col1, col2 = st.columns(2, vertical_alignment="bottom")
            with col1:
                if has_profile():
                    st.download_button(
                        "⬇️ Download My Data",
                        data=export_data(get_profile(), get_template(), get_style(), app_state.collect_extras()),
                        file_name=DOWNLOAD_FILE_NAME, mime="application/json", width="stretch",
                        key="download_my_data",
                        help="Your details, choices, job tracker, calendar, versions and cover letter.")
                else:
                    st.caption("Download My Data appears after you save your details.")
                st.button("🧪 Load sample profile", key="load_sample", width="stretch",
                          on_click=_on_sample, args=(load_into_form,),
                          help="Fills the form with a fictional person so you can explore every feature.")
            with col2:
                st.file_uploader("Upload My Data (.json)", type=["json"], key="upload_my_data",
                                 on_change=_on_upload, args=(load_into_form,),
                                 help="A file made earlier with Download My Data.")
        with tab_import:
            st.caption("PDF, Word (.docx) or text, up to 2 MB. The file is read once and never stored. "
                       "You check everything before saving.")
            if ai_service.is_configured():
                st.checkbox("Read it with Gemini (more accurate for unusual layouts)", key="import_with_ai",
                            help="Gemini copies details into the boxes. Anything not found in your file is dropped.")
            st.file_uploader("Import an existing resume", type=["pdf", "docx", "txt"], key="import_resume_file",
                             on_change=_on_import, args=(load_into_form,))
        with tab_profiles:
            profiles = app_state.saved_profiles()
            col1, col2 = st.columns(2, vertical_alignment="bottom")
            with col1:
                st.text_input("Save current details as", key="profile_name", max_chars=MAX_PROFILE_NAME,
                              placeholder="e.g. Data roles")
                st.button("💾 Save as profile", key="save_named_profile", on_click=_on_save_named,
                          width="stretch")
            with col2:
                if profiles:
                    st.selectbox("Saved profiles", list(profiles), key="open_profile_pick")
                    c1, c2 = st.columns(2)
                    c1.button("📂 Open", key="open_named_profile", on_click=_on_open_named,
                              args=(load_into_form,), width="stretch")
                    c2.button("🗑️ Delete", key="delete_named_profile", on_click=_on_delete_named,
                              width="stretch")
                else:
                    st.caption("No saved profiles yet. Save your details, give them a name and click "
                               "Save as profile.")

    message = st.session_state.pop(MESSAGE_KEY, None)
    if message:
        kind, text, notes = message
        (st.success if kind == "ok" else st.error)(text)
        for note in notes:
            st.info(note)
