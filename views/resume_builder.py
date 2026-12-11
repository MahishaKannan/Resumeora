"""
Build Resume page: the profile editor and the AI resume.

Profile editor (client requirement 2):
- Seven tabs: Personal & links, Career, Education, Skills, Projects,
  Experience, Certificates & research.
- A live preview next to the form that updates as you type (a draft made
  only from your own words), and a profile strength score with tips.
- Toolbar: Download / Upload My Data, import an existing resume, load a
  fictional sample profile, and named saved profiles.
- "Save My Details" checks everything; errors name the tab to fix.

AI resume (client requirement 3), after saving:
- Optionally target a job: paste its description (or pick one from the
  Job Tracker). Keywords from the job are used only where your own
  details match, and missing keywords are listed for you.
- Professional or Impressive style. Gemini improves the wording; the code
  keeps every fact and fact-checks every sentence.
- Edit any AI text yourself, improve a single bullet with AI, choose the
  template, colour theme and one-page fit, and download PDF, Word or TXT.
- Without a Gemini key everything except the AI writing still works, and
  a draft resume made from your own words can be downloaded.
"""

import streamlit as st

from components import resume_form
from components.design_picker import design_picker, template_picker  # noqa: F401 - template_picker re-exported
from components.download_panel import cached_exports, render_downloads
from components.profile_links import render_profile_links
from components.profile_tools import MESSAGE_KEY, render_toolbar
from components.resume_preview import render_resume_preview, resume_html
from components.ui import ai_loader, page_header
from services import activity, ai_service
from services.bullet_improver import improve_bullet
from services.keywords import chips_html
from services.profile_strength import profile_strength
from services.resume_generator import ResumeGenerationError, draft_resume, generate_resume, job_keywords
from services.versions import add_version, make_version
from utils import app_state
from utils.profile_model import (
    MAX_CERTIFICATIONS,
    MAX_EXPERIENCE,
    MAX_PROJECTS,
    MAX_RESEARCH,
    TEMPLATE_NAMES,  # noqa: F401 - kept for older imports
    upgrade_profile,
)
from utils.session import (
    clear_resume,
    get_profile,
    get_resume,
    get_style,
    get_template,
    get_theme,
    has_profile,
    save_profile,
    save_resume,
    save_style,
)
from utils.validators import EDITOR_TABS, tab_for_error, validate_profile

MAX_ENTRIES = 5  # kept for older code that imports it; per-section limits are below
FORM_TABS = EDITOR_TABS
TAB_ICONS = dict(zip(EDITOR_TABS, ["👤", "🎯", "🎓", "🛠️", "💡", "💼", "🏅"]))

# Widget keys of the form. They are cleared after Upload My Data so the
# form shows the uploaded values instead of what was typed before.
FORM_KEYS = ["name", "headline", "email", "phone", "location", "linkedin", "github",
             "leetcode", "portfolio", "target_role", "objective", "degree", "college",
             "graduation_year", "cgpa", "technical_skills", "soft_skills",
             "project_count", "experience_count", "certification_count", "research_count"]
FORM_KEY_PREFIXES = ("project_", "exp_", "cert_", "research_")
UPLOAD_MESSAGE_KEY = MESSAGE_KEY


def _load_into_form(profile: dict) -> None:
    """Show an uploaded profile in the form.

    Every form widget is given its new value under its own key, so the
    form shows the uploaded details instead of what was typed before.
    """
    for key in list(st.session_state.keys()):
        if key in FORM_KEYS or (isinstance(key, str) and key.startswith(FORM_KEY_PREFIXES)):
            del st.session_state[key]
    personal, career, education = profile["personal"], profile["career"], profile["education"]
    values = {**personal, **career, **education,
              "technical_skills": list(profile["skills"]["technical"]),
              "soft_skills": list(profile["skills"]["soft"])}
    counts = _default_counts(profile)
    values.update(dict(zip(COUNT_KEYS, counts)))

    def entry(items, i):
        return items[i] if i < len(items) else {}

    for i in range(counts[0]):
        p = entry(profile["projects"], i)
        values.update({f"project_name_{i}": p.get("name", ""), f"project_tech_{i}": p.get("technologies", ""),
                       f"project_description_{i}": p.get("description", ""),
                       f"project_github_{i}": p.get("github_url", ""), f"project_demo_{i}": p.get("demo_url", "")})
    for i in range(counts[1]):
        j = entry(profile["experience"], i)
        values.update({f"exp_role_{i}": j.get("role", ""), f"exp_company_{i}": j.get("company", ""),
                       f"exp_duration_{i}": j.get("duration", ""), f"exp_description_{i}": j.get("description", "")})
    for i in range(counts[2]):
        c = entry(profile["certifications"], i)
        values.update({f"cert_name_{i}": c.get("name", ""), f"cert_issuer_{i}": c.get("issuer", ""),
                       f"cert_date_{i}": c.get("date", ""), f"cert_url_{i}": c.get("url", "")})
    for i in range(counts[3]):
        r = entry(profile["research"], i)
        values.update({f"research_title_{i}": r.get("title", ""), f"research_venue_{i}": r.get("venue", ""),
                       f"research_year_{i}": r.get("year", ""), f"research_summary_{i}": r.get("summary", ""),
                       f"research_url_{i}": r.get("url", "")})
    for key, value in values.items():
        st.session_state[key] = value


COUNT_KEYS = ["project_count", "experience_count", "certification_count", "research_count"]


def _default_counts(saved: dict) -> tuple[int, int, int, int]:
    """How many boxes to show for saved data: one per entry (at least one where useful)."""
    return (
        min(MAX_PROJECTS, max(1, len(saved["projects"]))),
        min(MAX_EXPERIENCE, max(1, len(saved["experience"]))),
        min(MAX_CERTIFICATIONS, max(1, len(saved["certifications"]))),
        min(MAX_RESEARCH, len(saved["research"])),
    )


def _seed_counts(saved: dict) -> None:
    for key, value in zip(COUNT_KEYS, _default_counts(saved)):
        if key not in st.session_state:
            st.session_state[key] = value


def _count(label: str, key: str, low: int, high: int) -> int:
    """How many boxes to show for a repeating section (inside its tab)."""
    return int(st.number_input(label, min_value=low, max_value=high, key=key))


def _show_errors(errors: list[str]) -> None:
    """List the errors grouped by the tab where they can be fixed."""
    lines = ["Please fix the following:", ""]
    for tab in FORM_TABS:
        in_tab = [e for e in errors if tab_for_error(e) == tab]
        if in_tab:
            lines.append(f"**{TAB_ICONS[tab]} {tab} tab**")
            lines += [f"- {e}" for e in in_tab]
            lines.append("")
    st.error("\n".join(lines))


def _show_summary(profile: dict) -> None:
    """Show a short read-only summary of the saved details."""
    personal = profile["personal"]
    education = profile["education"]
    with st.expander("📋 Review your saved details", expanded=True):
        headline = f" · {personal['headline']}" if personal.get("headline") else ""
        st.markdown(f"**{personal['name']}** · {profile['career']['target_role']}{headline}")
        st.write(f"{personal['email']} · {personal['phone']}")
        st.write(
            f"🎓 {education['degree']}, {education['college']} "
            f"({education['graduation_year']})"
        )
        st.write("🛠️ " + ", ".join(profile["skills"]["technical"]))
        st.write(
            f"💡 {len(profile['projects'])} project(s) · "
            f"💼 {len(profile['experience'])} experience entry(ies) · "
            f"🏅 {len(profile['certifications'])} certification(s) · "
            f"🔬 {len(profile.get('research', []))} research paper(s)"
        )


def _editor(saved: dict) -> dict:
    """The seven tabs. Returns the profile exactly as currently typed (not yet saved)."""
    tabs = st.tabs([f"{TAB_ICONS[t]} {t}" for t in FORM_TABS])
    with tabs[0]:
        personal = resume_form.personal_details(saved["personal"])
    with tabs[1]:
        career = resume_form.career_details(saved["career"])
    with tabs[2]:
        education = resume_form.education_details(saved["education"])
    with tabs[3]:
        skills = resume_form.skills_details(saved["skills"])
    with tabs[4]:
        projects = resume_form.projects_details(
            saved["projects"], _count("How many projects?", "project_count", 1, MAX_PROJECTS))
    with tabs[5]:
        experience = resume_form.experience_details(
            saved["experience"], _count("How many internships or jobs?", "experience_count", 1, MAX_EXPERIENCE))
    with tabs[6]:
        certifications = resume_form.certifications_details(
            saved["certifications"], _count("How many certificates?", "certification_count", 0, MAX_CERTIFICATIONS))
        research = resume_form.research_details(
            saved["research"], _count("How many research papers?", "research_count", 0, MAX_RESEARCH))
    return {"personal": personal, "career": career, "education": education, "skills": skills,
            "projects": projects, "experience": experience, "certifications": certifications,
            "research": research}


def _strength(profile: dict) -> None:
    result = profile_strength(profile)
    st.markdown(
        f'<div class="rz-strength"><div class="rz-strength-top"><span>💪 Profile strength</span>'
        f'<strong>{result["score"]}% · {result["level"]}</strong></div>'
        f'<div class="rz-meter" role="progressbar" aria-valuenow="{result["score"]}" aria-valuemin="0" '
        f'aria-valuemax="100"><span style="width:{result["score"]}%"></span></div></div>',
        unsafe_allow_html=True,
    )
    if result["tips"]:
        with st.expander(f"💡 {len(result['tips'])} tip(s) to strengthen your profile"):
            for tip in result["tips"][:8]:
                st.write(f"- {tip}")


def _live_preview(profile: dict) -> None:
    with st.container(key="rz_live_preview"):
        st.markdown('<div class="rz-live-title">👀 Live preview</div>'
                    '<div class="rz-live-text">Updates as you type. A draft from your own words, '
                    "shown in your chosen template.</div>", unsafe_allow_html=True)
        if not (profile["personal"]["name"] or profile["career"]["target_role"]):
            st.caption("Start typing your name and target role to see your resume take shape.")
            return
        st.markdown(f'<div class="rz-live-scroll">{resume_html(draft_resume(profile), get_template(), get_theme())}'
                    "</div>", unsafe_allow_html=True)


def render() -> None:
    """Draw the Build Resume page."""
    page_header(
        "Build Resume",
        "Your details,",
        "Seven short tabs with a live preview. Fields marked * are required.",
        highlight="beautifully organised",
    )

    render_toolbar(_load_into_form)

    saved, _ = upgrade_profile(get_profile())  # older saved data gains the new fields
    _seed_counts(saved)
    strength_slot = st.container()
    form_col, preview_col = st.columns([3, 2], gap="large")
    with form_col:
        with st.container(key="rz_profile_form"):
            profile = _editor(saved)
            st.write("")
            submitted = st.button("💾 Save My Details", key="save_details", width="stretch", type="primary")
    with preview_col:
        _live_preview(profile)
    with strength_slot:
        _strength(profile)

    if submitted:
        errors = validate_profile(profile)
        if errors:
            _show_errors(errors)
        else:
            save_profile(profile)
            clear_resume()  # the old resume no longer matches the new details
            activity.log("💾", "Saved your details")
            # Redraw once so Download My Data (at the top) includes these details.
            st.session_state[UPLOAD_MESSAGE_KEY] = (
                "ok",
                "Your details are saved. You can now download them or generate your resume below.",
                [],
            )
            st.rerun()

    if has_profile():
        saved_profile, _ = upgrade_profile(get_profile())
        render_profile_links(saved_profile["personal"])
        _show_summary(saved_profile)
        _ai_resume_section()


STYLE_HELP = {
    "Professional": "Formal and neutral. Best for corporate roles, job portals and ATS screening.",
    "Impressive": "Confident, stronger verbs. Best for startups, internships and project showcases. "
                  "Still strictly factual.",
}
GENERATING_KEY = "rz_generating"
AI_ERROR_KEY = "rz_ai_error"
REV_KEY = "rz_resume_rev"
IMPROVE_KEY = "rz_improve_options"


def _on_style_change() -> None:
    """Store the style picked in the picker (a Streamlit callback)."""
    save_style(st.session_state["style_picker"])


def _start_generation() -> None:
    """Runs when Generate is clicked: the next run shows the loader and calls Gemini."""
    st.session_state[GENERATING_KEY] = True


def _style_picker() -> str:
    """Professional / Impressive picker, stored under the resume_style key."""
    st.session_state["style_picker"] = get_style()  # always show the saved choice
    st.radio(
        "Writing style", list(STYLE_HELP), key="style_picker", horizontal=True,
        on_change=_on_style_change,
        help="Both styles use exactly the same facts and fact checks. Only the wording changes.",
    )
    style = get_style()
    st.markdown(f'<div class="rz-style-help">{STYLE_HELP[style]}</div>', unsafe_allow_html=True)
    return style


def _bump_revision() -> None:
    st.session_state[REV_KEY] = st.session_state.get(REV_KEY, 0) + 1
    st.session_state.pop(IMPROVE_KEY, None)


def _run_generation(style: str, job: dict) -> None:
    """Show the animated loading card while Gemini writes, then redraw the page."""
    loading = st.empty()
    loading.markdown(ai_loader(style), unsafe_allow_html=True)
    try:
        resume = generate_resume(get_profile(), ai_service.generate_json, style,
                                 job if job.get("description") else None)
    except (ai_service.AIServiceError, ResumeGenerationError) as error:
        st.session_state[AI_ERROR_KEY] = str(error)
    else:
        save_resume(resume)
        _bump_revision()
        activity.log("✨", f"Generated a resume ({style} style)")
    finally:
        st.session_state.pop(GENERATING_KEY, None)
        loading.empty()
    st.rerun()  # redraw: the button turns into "Regenerate" and the preview appears


def _on_target_change() -> None:
    app_state.put(app_state.TARGET_JOB_KEY, {
        "title": st.session_state.get("tj_title", "").strip(),
        "company": st.session_state.get("tj_company", "").strip(),
        "description": st.session_state.get("tj_description", "").strip()})


def _use_tracker_job() -> None:
    pick = st.session_state.get("tj_from_tracker")
    job = next((j for j in app_state.jobs() if j["id"] == pick), None)
    if job:
        app_state.set_target_job(job["role"], job["company"], job["job_description"])


def _target_job_box() -> dict:
    job = app_state.target_job()
    for key, field in (("tj_title", "title"), ("tj_company", "company"), ("tj_description", "description")):
        st.session_state.setdefault(key, job[field])
    with st.expander("🎯 Target a specific job (optional)", expanded=bool(job["description"])):
        st.caption("Paste the job description. Gemini focuses your resume on it, using the job's keywords "
                   "only where your own details match. It never adds skills you don't list.")
        tracker = [j for j in app_state.jobs() if j.get("job_description")]
        if tracker:
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            c1.selectbox("Fill from Job Tracker", [j["id"] for j in tracker], key="tj_from_tracker",
                         format_func=lambda i: next(f"{j['role']} at {j['company']}" for j in tracker if j["id"] == i))
            c2.button("Use this job", key="tj_use_tracker", on_click=_use_tracker_job, width="stretch")
        c1, c2 = st.columns(2)
        c1.text_input("Job title", key="tj_title", on_change=_on_target_change, max_chars=120)
        c2.text_input("Company", key="tj_company", on_change=_on_target_change, max_chars=120)
        st.text_area("Job description", key="tj_description", on_change=_on_target_change, height=160,
                     max_chars=8000, placeholder="Paste the full job description here.")
        job = app_state.target_job()
        if job["description"]:
            result = job_keywords(get_profile(), job["description"])
            st.markdown(
                f'<div class="rz-kw-box"><strong>Keywords already in your details ({result["score"]}% estimated '
                f'match):</strong><br>{chips_html(result["matched"], "rz-kw-ok")}'
                f'{chips_html(result["partial"], "rz-kw-mid")}<br><strong>Missing from your details</strong> '
                f'(add them only if they are true):<br>{chips_html(result["missing"], "rz-kw-miss") or "None"}</div>',
                unsafe_allow_html=True)
    return job


def _no_ai_section() -> None:
    st.info(
        "AI writing needs a Gemini API key. Add GEMINI_API_KEY to the `.env` file "
        "(copy `.env.example` to `.env`) and restart the app. Everything else keeps working: below is a "
        "draft made only from your own words, ready to download."
    )
    _design_and_downloads(draft_resume(get_profile(), get_style()))


def _ai_resume_section() -> None:
    """Target job, style picker, Generate button and, once generated, review, edit and download."""
    st.markdown(
        '<div class="form-section"><h3>✨ AI Resume Generation</h3>'
        "<p>Gemini improves the wording of your details. It never changes your facts.</p></div>",
        unsafe_allow_html=True,
    )

    if not ai_service.is_configured():
        _no_ai_section()
        return

    job = _target_job_box()
    style = _style_picker()
    generating = st.session_state.get(GENERATING_KEY, False)
    button_label = "🔄 Regenerate Resume" if get_resume() else "✨ Generate Resume with AI"
    if job["description"]:
        button_label += " for this job"
    st.button(button_label, width="stretch", on_click=_start_generation,
              disabled=generating, key="generate_resume")
    used, limit = ai_service.usage()
    st.caption(f"AI requests this visit: {used} of {limit}.")

    if generating:
        _run_generation(style, job)

    error = st.session_state.pop(AI_ERROR_KEY, None)
    if error:
        st.error(error)

    resume = get_resume()
    if resume:
        if resume.get("style", "Professional") != style:
            st.info(f"You changed the style. Click Regenerate to rewrite in the {style} style. "
                    "The resume below is still in the "
                    f"{resume.get('style', 'Professional')} style.")
        _show_preview(resume)


def _review_notes(resume: dict) -> None:
    st.success(
        "Your resume is ready. Please review it carefully before using it. "
        "Your name, contact details, education, skills, companies and dates "
        "come directly from your form."
    )
    st.markdown(
        '<div class="rz-review-note">🔍 AI-written text. Please review every line before you '
        "download. The fact check is a safety net, not a guarantee.</div>",
        unsafe_allow_html=True,
    )
    target = resume.get("target_job")
    if target:
        st.markdown(
            f'<div class="rz-kw-box"><strong>Targeted at {target["title"] or "your job"}'
            f'{" at " + target["company"] if target["company"] else ""}: estimated keyword match '
            f'{target["keyword_score"]}%</strong><br>{chips_html(target["matched"], "rz-kw-ok")}'
            f'{chips_html(target["partial"], "rz-kw-mid")}{chips_html(target["missing"], "rz-kw-miss")}</div>',
            unsafe_allow_html=True)
    missing = resume.get("missing_information") or []
    if missing:
        with st.expander(f"🧩 {len(missing)} thing(s) missing that could make this resume stronger"):
            st.caption("Add these to your details only if they are true. Nothing was invented to fill them.")
            for note in missing:
                st.write(f"- {note}")
    removed = resume.get("removed_statements") or []
    if removed:
        with st.expander(f"🛡️ {len(removed)} AI statement(s) removed by the fact check"):
            st.caption("These contained numbers, tools or achievement words that are not in your "
                       "details. The entry they belonged to now uses your original description.")
            for statement in removed:
                st.write(f"- {statement}")


def _edit_panel(resume: dict) -> None:
    """Let the user change any AI-written text. Their edits are their own words."""
    rev = st.session_state.get(REV_KEY, 0)
    with st.expander("✏️ Edit the resume text"):
        st.caption("Change any wording. One bullet per line. Facts like names, dates and companies come from "
                   "your details: change those in the tabs above.")
        st.text_area("Professional summary", value=resume.get("summary", ""), key=f"ed_summary_{rev}", height=110)
        for i, project in enumerate(resume.get("projects", [])):
            st.text_area(f"Project: {project['name']}", value="\n".join(project["bullets"]),
                         key=f"ed_proj_{rev}_{i}", height=100)
        for i, job in enumerate(resume.get("experience", [])):
            st.text_area(f"Experience: {job['role']}", value="\n".join(job["bullets"]),
                         key=f"ed_exp_{rev}_{i}", height=100)
        if st.button("✅ Apply my edits", key="apply_edits"):
            updated = dict(resume)
            updated["summary"] = st.session_state[f"ed_summary_{rev}"].strip()
            updated["projects"] = [
                {**p, "bullets": [b.strip() for b in st.session_state[f"ed_proj_{rev}_{i}"].splitlines() if b.strip()]}
                for i, p in enumerate(resume.get("projects", []))]
            updated["experience"] = [
                {**j, "bullets": [b.strip() for b in st.session_state[f"ed_exp_{rev}_{i}"].splitlines() if b.strip()]}
                for i, j in enumerate(resume.get("experience", []))]
            updated["edited"] = True
            save_resume(updated)
            _bump_revision()
            activity.log("✏️", "Edited the resume text")
            st.rerun()


def _improver(resume: dict) -> None:
    """Improve one bullet with AI; the user picks a suggestion or keeps theirs."""
    bullets = []
    for kind, entries in (("projects", resume.get("projects", [])), ("experience", resume.get("experience", []))):
        for i, entry in enumerate(entries):
            title = entry.get("name") or entry.get("role", "")
            for j, bullet in enumerate(entry.get("bullets", [])):
                bullets.append((kind, i, j, title, bullet))
    if not bullets:
        return
    with st.expander("🪄 Improve one bullet with AI"):
        pick = st.selectbox("Bullet to improve", range(len(bullets)), key="imp_pick",
                            format_func=lambda n: f"{bullets[n][3]}: {bullets[n][4][:90]}")
        kind, i, j, title, bullet = bullets[pick]
        if st.button("✨ Suggest better versions", key="imp_go"):
            source = upgrade_profile(get_profile())[0][kind]
            entry = source[i] if i < len(source) else {}
            details = " ".join(str(v) for v in entry.values())
            with st.spinner("Gemini is rewriting this bullet..."):
                try:
                    st.session_state[IMPROVE_KEY] = {"pick": pick, **improve_bullet(
                        bullet, details, get_profile(), resume.get("style", "Professional"))}
                except (ai_service.AIServiceError, ValueError) as error:
                    st.error(str(error))
        options = st.session_state.get(IMPROVE_KEY)
        if options and options.get("pick") == pick:
            choice = st.radio("Pick a version (fact-checked against this entry)", options["options"], key="imp_choice")
            if options["removed"]:
                st.caption(f"{len(options['removed'])} suggestion(s) were dropped by the fact check.")
            if st.button("Use this version", key="imp_apply"):
                updated = dict(resume)
                entries = [dict(e) for e in updated[kind]]
                entries[i]["bullets"] = [choice if n == j else b for n, b in enumerate(entries[i]["bullets"])]
                updated[kind] = entries
                save_resume(updated)
                _bump_revision()
                activity.log("🪄", "Improved a bullet with AI")
                st.rerun()


def _save_version_box(resume: dict) -> None:
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    c1.text_input("Version name (optional)", key="version_label", max_chars=80,
                  placeholder="e.g. Data analyst - Sample Corp")
    if c2.button("📌 Save version", key="save_version", width="stretch"):
        version = make_version(get_profile(), resume, st.session_state.get("version_label", ""))
        app_state.put(app_state.VERSIONS_KEY, add_version(app_state.versions(), version))
        activity.log("📌", f"Saved version '{version['label']}'")
        st.success(f"Saved '{version['label']}'. Compare or restore it on the Version History page.")


def _design_and_downloads(resume: dict) -> None:
    st.markdown('<div class="form-section"><h3>🎨 Design</h3>'
                "<p>Five layouts and seven colour themes. Compare them all on the Templates page.</p></div>",
                unsafe_allow_html=True)
    template, theme, one_page = design_picker()
    files = cached_exports(resume, template, theme, one_page)
    render_resume_preview(resume, template, theme, files["scale"])
    render_downloads(resume, template, theme=theme, one_page=one_page, files=files)


def _show_preview(resume: dict) -> None:
    """Review notes, editing tools, design choices, preview and downloads."""
    _review_notes(resume)
    _edit_panel(resume)
    _improver(resume)
    _design_and_downloads(resume)
    _save_version_box(resume)
