"""
Cover Letter page (Phase 7).

What it does (all of it works today):
1. Explains what a cover letter is for, with three short tips.
2. A guided form: job details, then the letter in three parts
   (opening, main paragraph, closing). Name and contact details are
   filled in from Build Resume when they are saved there.
3. A live letter preview with a word count.
4. PDF and Word downloads of the finished letter.

Client upgrade: "Write it with AI" drafts the letter with Gemini for a
specific job, in a chosen tone and length, highlighting the projects,
roles or skills the user picks. Every sentence is fact-checked, and the
draft fills the same boxes so the user edits it before downloading.
Downloads: PDF, Word and TXT.

The letter is kept in st.session_state["cover_letter"] for this visit.
"""

from datetime import date
from html import escape

import streamlit as st

from components.ui import page_header, usage_caption
from services import activity, ai_service
from services import cover_letter as cl
from services.cover_letter_ai import LENGTHS, TONES, generate_letter, highlight_options
from services.export_files import DOCX_MIME, PDF_MIME, TXT_MIME
from utils import app_state
from utils.profile_model import upgrade_profile
from utils.session import get_profile, has_profile

LETTER_KEY = "cover_letter"
WIDGET_PREFIX = "cl_"

TIPS = [
    ("🎯", "Write for one job", "Name the company and the role, and say why this job interests you."),
    ("🧩", "Connect, don't repeat", "Pick one or two projects or experiences and explain how they fit the role."),
    ("✂️", "Keep it short", "Three to four short paragraphs, about 250 to 400 words, on one page."),
]


def _seed_widgets(letter: dict) -> None:
    """Give each form box its saved value (only once, so typing is never overwritten)."""
    for field in cl.LETTER_FIELDS:
        st.session_state.setdefault(WIDGET_PREFIX + field, letter.get(field, ""))


def _current_letter() -> dict:
    letter = st.session_state.get(LETTER_KEY)
    if letter is None:
        letter = cl.empty_letter(get_profile())
        letter["date"] = date.today().strftime("%d %B %Y")
    return letter


def _intro() -> None:
    cards = "".join(
        f'<div class="rz-glass rz-tip"><div class="rz-icon">{icon}</div><h3>{title}</h3><p>{text}</p></div>'
        for icon, title, text in TIPS
    )
    st.markdown(f'<div class="rz-tips">{cards}</div>', unsafe_allow_html=True)


AI_MESSAGE_KEY = "rz_cl_ai_message"


def _ai_panel() -> None:
    """Draft the letter with Gemini. Runs before the form so the draft can fill its boxes."""
    with st.expander("✨ Write it with AI (Gemini)", expanded=has_profile() and not st.session_state.get(LETTER_KEY)):
        if not has_profile():
            st.info("AI letters use your saved details. Save them on Build Resume first.")
            return
        if not ai_service.is_configured():
            st.info("AI letters need a Gemini API key. Add GEMINI_API_KEY to the .env file (copy .env.example to "
                    ".env) and restart. You can still write the letter yourself below.")
            return
        profile = upgrade_profile(get_profile())[0]
        job = app_state.target_job()
        st.session_state.setdefault("ai_cl_company", job["company"])
        st.session_state.setdefault("ai_cl_role", job["title"] or profile["career"]["target_role"])
        st.session_state.setdefault("ai_cl_jd", job["description"])
        c1, c2, c3 = st.columns(3)
        c1.text_input("Company *", key="ai_cl_company", max_chars=120)
        c2.text_input("Job title *", key="ai_cl_role", max_chars=120)
        c3.text_input("Hiring manager (optional)", key="ai_cl_manager", max_chars=80)
        st.text_area("Job description (recommended)", key="ai_cl_jd", height=120, max_chars=8000)
        c1, c2 = st.columns(2)
        tone = c1.radio("Tone", list(TONES), key="ai_cl_tone", horizontal=True)
        length = c2.radio("Length", list(LENGTHS), key="ai_cl_length", horizontal=True, index=1,
                          help="Short about 150-220 words, Medium 250-350, Long 350-450.")
        highlights = st.multiselect("Highlight these (optional)", highlight_options(profile), key="ai_cl_highlights",
                                    max_selections=4)
        if st.button("✨ Write my letter", key="ai_cl_go", type="primary", width="stretch"):
            job = {"company": st.session_state["ai_cl_company"].strip(), "role": st.session_state["ai_cl_role"].strip(),
                   "manager": st.session_state.get("ai_cl_manager", "").strip(),
                   "job_description": st.session_state.get("ai_cl_jd", "")}
            with st.spinner("Gemini is writing your letter..."):
                try:
                    draft = generate_letter(profile, job, tone, length, highlights)
                except (ai_service.AIServiceError, ValueError) as error:
                    st.error(str(error))
                else:
                    values = {"company": job["company"], "role": job["role"], "manager": job["manager"],
                              "opening": draft["opening"], "body": draft["body"], "closing": draft["closing"]}
                    for field, value in values.items():
                        st.session_state[WIDGET_PREFIX + field] = value
                    letter = {**_current_letter(), **values}
                    if not cl.validate_letter(letter):
                        st.session_state[LETTER_KEY] = letter
                    activity.log("✉️", f"Drafted a cover letter ({tone}, {length})")
                    note = f"Draft ready ({draft['words']} words). Review and edit it in the boxes below."
                    if draft["removed"]:
                        note += f" {len(draft['removed'])} sentence(s) were removed by the fact check."
                    st.session_state[AI_MESSAGE_KEY] = (note, draft["removed"])
        usage_caption()


def _form(letter: dict) -> tuple[bool, dict]:
    _seed_widgets(letter)
    if not has_profile():
        st.info("Tip: save your details on Build Resume and your name and contact details "
                "will be filled in here automatically.")
    with st.form("cover_letter_form", border=False):
        st.markdown('<div class="rz-form-step">1 · About you</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.text_input("Your name *", key="cl_name")
        c2.text_input("Email", key="cl_email")
        c1.text_input("Phone", key="cl_phone")
        c2.text_input("Your city", key="cl_location")
        st.markdown('<div class="rz-form-step">2 · The job</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.text_input("Company name *", key="cl_company", placeholder="e.g. Northwind Labs")
        c2.text_input("Job title *", key="cl_role", placeholder="e.g. Python Developer Intern")
        c1.text_input("Hiring manager (optional)", key="cl_manager",
                      placeholder="Leave empty for 'Dear Hiring Manager'")
        c2.text_input("Company location (optional)", key="cl_company_location")
        st.text_input("Date", key="cl_date")
        st.markdown('<div class="rz-form-step">3 · Your letter</div>', unsafe_allow_html=True)
        st.text_area("Opening: the role and why it interests you", key="cl_opening", height=110,
                     placeholder="I am writing to apply for the ... role at ... because ...")
        st.text_area("Main paragraph: why you are a good fit *", key="cl_body", height=180,
                     placeholder="Mention one or two real projects, skills or experiences and how they "
                                 "match the job. Leave a blank line to start a new paragraph.")
        st.text_area("Closing: thank them and invite a next step", key="cl_closing", height=100,
                     placeholder="Thank you for your time. I would welcome the chance to discuss ...")
        st.selectbox("Sign-off", cl.SIGN_OFFS, key="cl_sign_off")
        submitted = st.form_submit_button("✉️ Update My Letter", width="stretch")
    typed = {field: str(st.session_state.get(WIDGET_PREFIX + field, "")).strip() for field in cl.LETTER_FIELDS}
    return submitted, typed


def _preview(letter: dict) -> None:
    recipient = "".join(f"<div>{escape(line)}</div>" for line in cl.recipient_lines(letter))
    body = "".join(f"<p>{escape(p)}</p>" for p in cl.paragraphs(letter))
    subject = f'<p class="rz-letter-subject">{escape(cl.subject_line(letter))}</p>' if cl.subject_line(letter) else ""
    date_html = f'<div class="rz-letter-date">{escape(letter["date"])}</div>' if letter.get("date") else ""
    st.markdown(
        '<div class="rz-letter">'
        f'<div class="rz-letter-name">{escape(letter["name"])}</div>'
        f'<div class="rz-letter-contact">{escape(cl.contact_line(letter))}</div>'
        f'<div class="rz-letter-rule"></div>{date_html}'
        f'<div class="rz-letter-to">{recipient}</div>{subject}'
        f"<p>{escape(cl.greeting(letter))}</p>{body}"
        f'<p class="rz-letter-sign">{escape(letter.get("sign_off") or cl.DEFAULT_SIGN_OFF)}<br>'
        f"<strong>{escape(letter['name'])}</strong></p></div>",
        unsafe_allow_html=True,
    )


def _downloads(letter: dict) -> None:
    pdf_col, docx_col, txt_col = st.columns(3)
    for column, fmt, label, builder, mime in [
        (pdf_col, "pdf", "📄 Download letter (PDF)", cl.letter_pdf, PDF_MIME),
        (docx_col, "docx", "📝 Download letter (Word)", cl.letter_docx, DOCX_MIME),
        (txt_col, "txt", "🧾 Download letter (TXT)", cl.letter_txt, TXT_MIME),
    ]:
        with column:
            try:
                data = builder(letter)
            except Exception:  # noqa: BLE001 - never crash the page because of an export
                st.error(f"We couldn't create the {fmt.upper()} file this time. Please try again.")
            else:
                st.download_button(label, data=data, file_name=cl.letter_file_name(letter, fmt),
                                   mime=mime, width="stretch", key=f"cover_letter_{fmt}")


def render() -> None:
    """Draw the Cover Letter page."""
    page_header(
        "Cover Letter",
        "Your letter,",
        "A cover letter tells an employer why you want this job and why you fit it. "
        "Draft it with AI or write it yourself; Resumeora lays it out, checks it and makes the files.",
        highlight="your own words",
    )
    _intro()
    _ai_panel()
    message = st.session_state.pop(AI_MESSAGE_KEY, None)
    if message:
        st.success(message[0])
        if message[1]:
            with st.expander("🛡️ Sentences removed by the fact check"):
                for statement in message[1]:
                    st.write(f"- {statement}")
    letter = _current_letter()
    submitted, typed = _form(letter)
    if submitted:
        errors = cl.validate_letter(typed)
        if errors:
            st.error("Please fix the following:\n\n" + "\n".join(f"- {e}" for e in errors))
        else:
            st.session_state[LETTER_KEY] = typed
            letter = typed

    saved = st.session_state.get(LETTER_KEY)
    if not saved:
        st.markdown('<div class="rz-letter-empty">Your letter preview and downloads appear here after you '
                    "fill in the required fields (*) and click <strong>Update My Letter</strong>.</div>",
                    unsafe_allow_html=True)
        return
    words = cl.word_count(saved)
    low, high = cl.IDEAL_WORDS
    advice = ("a good length" if low <= words <= high else
              "a little short; most letters are 250 to 400 words" if words < low else
              "a little long; try to keep it to about one page")
    st.markdown(f'<div class="form-section"><h3>📄 Preview</h3><p>{words} words: {advice}.</p></div>',
                unsafe_allow_html=True)
    _preview(saved)
    _downloads(saved)
