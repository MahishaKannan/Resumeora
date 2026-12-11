"""Career Messages page: LinkedIn headlines and About section, plus five kinds of career email."""

import json
from html import escape

import streamlit as st
import streamlit.components.v1 as components

from components.ui import ai_unavailable, need_profile, page_header, section, usage_caption
from services import activity, ai_service
from services.career_messages import MESSAGE_TYPES, TONES, generate_messages, message_txt
from utils import app_state

RESULT_KEY = "rz_messages"


def copy_button(text: str, key: str) -> None:
    """A small Copy button (runs only in the browser; nothing is sent anywhere)."""
    payload = json.dumps(text)
    components.html(
        f"""<button id="b" style="font:600 14px system-ui;padding:8px 16px;border-radius:10px;cursor:pointer;
        border:1px solid #8B5CF6;background:#1B1030;color:#F5F0FF">📋 Copy</button>
        <script>const b=document.getElementById('b');b.onclick=async()=>{{try{{await navigator.clipboard.writeText({payload});
        b.textContent='✅ Copied';}}catch(e){{b.textContent='Select the text and press Ctrl+C';}}}};</script>""",
        height=48,
    )


def render() -> None:
    page_header("Career Messages", "Say it well,", "LinkedIn headlines and About sections, and application, "
                "follow-up, thank-you, networking and recruiter emails.", highlight="in your own facts")
    profile = need_profile("cm_go_builder")
    if profile is None:
        return
    if ai_unavailable("Career Messages"):
        return
    job = app_state.target_job()
    kind = st.selectbox("What do you want to write?", list(MESSAGE_TYPES), key="cm_kind")
    tone = st.radio("Tone", TONES, key="cm_tone", horizontal=True)
    if "LinkedIn" not in kind:
        c1, c2 = st.columns(2)
        st.session_state.setdefault("cm_company", job["company"])
        st.session_state.setdefault("cm_job_title", job["title"])
        c1.text_input("Company", key="cm_company", max_chars=120)
        c2.text_input("Job title", key="cm_job_title", max_chars=120)
        c1.text_input("Recipient name (optional)", key="cm_recipient", max_chars=80)
        c2.text_input("Recipient role (optional)", key="cm_recipient_role", max_chars=80,
                      placeholder="e.g. Recruiter, Hiring Manager")
        st.text_area("Anything to mention (optional)", key="cm_notes", height=90, max_chars=1500,
                     placeholder="e.g. We met at the campus career fair; my interview was on Tuesday.")
    if st.button(f"✍️ Write my {kind.lower()}", key="cm_go", type="primary", width="stretch"):
        details = {k: st.session_state.get(f"cm_{k}", "") for k in
                   ("company", "job_title", "recipient", "recipient_role", "notes")} if "LinkedIn" not in kind else {}
        if job["description"]:
            details["job_description"] = job["description"]
        with st.spinner("Gemini is writing..."):
            try:
                st.session_state[RESULT_KEY] = {"kind": kind, **generate_messages(profile, kind, details, tone)}
                st.session_state["cm_rev"] = st.session_state.get("cm_rev", 0) + 1
                activity.log("✉️", f"Wrote a {kind.lower()}")
            except (ai_service.AIServiceError, ValueError) as error:
                st.error(str(error))
    usage_caption()

    result = st.session_state.get(RESULT_KEY)
    if not result:
        return
    rev = st.session_state.get("cm_rev", 0)
    section("📝", result["kind"], "Edit anything before you copy it. Every sentence was fact-checked.")
    edited = []
    for i, message in enumerate(result["messages"]):
        label = f"Option {i + 1}" if len(result["messages"]) > 1 else "Message"
        subject = message["subject"]
        if subject:
            subject = st.text_input(f"{label} subject", value=subject, key=f"cm_subject_{rev}_{i}")
        body = st.text_area(label, value=message["body"], key=f"cm_body_{rev}_{i}",
                            height=70 if result["kind"] == "LinkedIn headline" else 260)
        copy_button((f"Subject: {subject}\n\n" if subject else "") + body, key=f"cm_copy_{rev}_{i}")
        edited.append({"subject": subject, "body": body})
    if result["removed"]:
        with st.expander(f"🛡️ {len(result['removed'])} sentence(s) removed by the fact check"):
            for statement in result["removed"]:
                st.markdown(f"- {escape(statement)}")
    st.download_button("🧾 Download as text", data=message_txt(result["kind"], edited), mime="text/plain",
                       file_name="Resumeora_" + result["kind"].replace(" ", "_") + ".txt", key="cm_download")
