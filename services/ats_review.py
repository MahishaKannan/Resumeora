"""
ATS and HR review.

Part 1 (instant, no AI): 15 automatic checks of the resume and, if a job
description is given, a keyword comparison with colour highlighting.
Part 2 (Gemini, optional): a panel of three AI reviewers with different
perspectives (ATS specialist, HR recruiter, hiring manager).

All scores are ESTIMATES to help improve the resume. Real applicant
tracking systems differ, and no score guarantees an interview.
"""

import re

from pydantic import BaseModel, Field

from services import fact_checker
from services.ai_service import AIServiceError
from services.ai_tasks import ask, keep_supported, profile_for_ai, trim
from services.keywords import extract_keywords, keyword_match, resume_text
from services.resume_checker import ALL_VERBS, FIRST_PERSON, first_word
from utils.validators import is_valid_email

PASS, WARN, FAIL, SKIP = "pass", "warn", "fail", "skip"
POINTS = {PASS: 1.0, WARN: 0.5, FAIL: 0.0}


def _check(name, status, detail, fix=""):
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def _bullets(resume):
    return [b for e in resume.get("projects", []) + resume.get("experience", []) for b in e.get("bullets", [])]


def run_checks(resume: dict, template: str = "", job_description: str = "") -> list[dict]:
    """The 15 checks. Each returns pass / warn / fail (or skip when it can't apply)."""
    personal = resume.get("personal", {})
    education = resume.get("education", {})
    skills = resume.get("skills", {})
    bullets = _bullets(resume)
    text = resume_text(resume)
    words = len(text.split())
    checks = []

    email = personal.get("email", "")
    checks.append(_check("Email address", PASS if is_valid_email(email) else FAIL,
                         "A valid email is shown." if is_valid_email(email) else "No valid email found.",
                         "Add a professional email address."))
    checks.append(_check("Phone number", PASS if personal.get("phone") else FAIL,
                         "Phone number shown." if personal.get("phone") else "No phone number.",
                         "Add a phone number with country code."))
    has_links = bool(personal.get("linkedin"))
    checks.append(_check("LinkedIn profile", PASS if has_links else WARN,
                         "LinkedIn link included." if has_links else "No LinkedIn link.",
                         "Recruiters often check LinkedIn. Add yours if you have one."))
    role = resume.get("target_role", "")
    checks.append(_check("Target job title", PASS if role else FAIL,
                         f'Job title shown: "{role}".' if role else "No target job title.",
                         "Add the job title you are applying for near your name."))
    summary_words = len(resume.get("summary", "").split())
    status = PASS if 25 <= summary_words <= 90 else WARN if summary_words else FAIL
    checks.append(_check("Professional summary", status, f"Summary has {summary_words} words.",
                         "Aim for 2-4 sentences (about 25-90 words) about your focus and strengths."))
    complete = all(education.get(f) for f in ("degree", "college", "graduation_year"))
    checks.append(_check("Education details", PASS if complete else FAIL,
                         "Degree, college and year are shown." if complete else "Education is incomplete.",
                         "Add degree, college and graduation year."))
    count = len(skills.get("technical", []))
    checks.append(_check("Skills section", PASS if count >= 6 else WARN if count >= 3 else FAIL,
                         f"{count} technical skills listed.", "List 6-12 relevant technical skills."))
    entries = len(resume.get("projects", [])) + len(resume.get("experience", []))
    checks.append(_check("Projects or experience", PASS if entries >= 2 else WARN if entries else FAIL,
                         f"{entries} project/experience entries.", "Show at least two projects or roles."))
    if bullets:
        verb_share = sum(1 for b in bullets if first_word(b).lower() in ALL_VERBS
                         or first_word(b).lower().endswith("ed")) / len(bullets)
        checks.append(_check("Action verbs", PASS if verb_share >= 0.7 else WARN if verb_share >= 0.4 else FAIL,
                             f"{round(verb_share * 100)}% of bullets start with an action verb.",
                             "Start bullets with verbs like Built, Analysed or Led (see Resume Checker)."))
        results = sum(1 for b in bullets if re.search(r"\d", b)) / len(bullets)
        checks.append(_check("Measurable results", PASS if results >= 0.3 else WARN,
                             f"{round(results * 100)}% of bullets include a number.",
                             "Where TRUE, add numbers (users, time saved, accuracy). Never invent them."))
        good_length = sum(1 for b in bullets if 8 <= len(b.split()) <= 30) / len(bullets)
        checks.append(_check("Bullet length", PASS if good_length >= 0.7 else WARN,
                             f"{round(good_length * 100)}% of bullets are 8-30 words.",
                             "Keep each bullet to one or two lines."))
    else:
        for name in ("Action verbs", "Measurable results", "Bullet length"):
            checks.append(_check(name, FAIL, "No bullet points found.", "Describe your projects or experience."))
    pronouns = sum(1 for b in bullets + [resume.get("summary", "")] if FIRST_PERSON.search(b))
    checks.append(_check("No first-person words", PASS if not pronouns else WARN,
                         "No I/my/we found." if not pronouns else f"{pronouns} line(s) use I/my/we.",
                         'Write "Built a dashboard" instead of "I built a dashboard".'))
    checks.append(_check("Length", PASS if 200 <= words <= 900 else WARN,
                         f"About {words} words.", "Most student resumes read best at 250-700 words (1 page)."))
    simple = template in ("Classic ATS", "Minimal Elegant", "Modern Professional", "Executive Timeline", "")
    checks.append(_check("ATS-friendly layout", PASS if simple else WARN,
                         f"{template or 'Your'} template keeps text in reading order." if simple else
                         "Two-column layouts can confuse some older ATS software.",
                         "For online portals, use Classic ATS and the .txt download."))
    if job_description.strip():
        match = keyword_match(text, extract_keywords(job_description))
        status = PASS if match["score"] >= 60 else WARN if match["score"] >= 35 else FAIL
        checks.append(_check("Job keywords", status, f"Estimated keyword match {match['score']}%.",
                             "Use the job's wording for skills you really have."))
    else:
        checks.append(_check("Job keywords", SKIP, "No job description given.",
                             "Paste a job description to compare keywords."))
    return checks


def ats_score(checks: list[dict]) -> int:
    scored = [c for c in checks if c["status"] != SKIP]
    return round(100 * sum(POINTS[c["status"]] for c in scored) / len(scored)) if scored else 0


# ---------- AI review panel ----------

REVIEWER_ROLES = ["ATS Specialist", "HR Recruiter", "Hiring Manager"]
REVIEWER_FOCUS = {
    "ATS Specialist": "keywords, standard headings, parsing and formatting for applicant tracking systems",
    "HR Recruiter": "first impression in a 30-second skim, clarity, professionalism and gaps",
    "Hiring Manager": "relevance of projects and experience to the role, depth of skills and real impact",
}


class Reviewer(BaseModel):
    role: str = ""
    score: int = 0
    verdict: str = ""
    strengths: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class PanelReview(BaseModel):
    reviewers: list[Reviewer] = Field(default_factory=list)


PANEL_TASK = (
    "You are a review panel of exactly three people, in this order: an ATS Specialist, an HR Recruiter and a "
    "Hiring Manager. Each reviews the candidate's resume from their own perspective (see 'reviewer_focus') "
    "for the target job. For each reviewer give: role, an estimated score from 0 to 100, a one-sentence "
    "verdict, up to 3 strengths, up to 3 concerns and up to 3 practical suggestions. Strengths must only "
    "describe what is really in the resume. Suggestions may recommend adding information ONLY if the "
    "candidate truly has it."
)


def ai_panel(resume: dict, profile: dict, job_description: str = "", ai_call=None) -> dict:
    """Ask Gemini for the 3-person review. Returns {"reviewers": [...], "removed": [...]}."""
    data = {"reviewer_focus": REVIEWER_FOCUS, "candidate": profile_for_ai(profile),
            "resume_summary": resume.get("summary", ""),
            "resume_bullets": _bullets(resume), "target_job_description": trim(job_description)}
    answer = ask(data, PANEL_TASK, PanelReview, ai_call)
    user_text = fact_checker.collect_user_text(profile) + " " + resume_text(resume).lower()
    reviewers, removed = [], []
    for role, reviewer in zip(REVIEWER_ROLES, answer.reviewers + [Reviewer()] * 3):
        strengths, dropped = keep_supported(reviewer.strengths[:3], user_text)
        removed += dropped
        reviewers.append({
            "role": role,  # fixed order and names, whatever Gemini called them
            "score": max(0, min(100, int(reviewer.score))),
            "verdict": reviewer.verdict.strip()[:300],
            "strengths": strengths,
            "concerns": [c.strip() for c in reviewer.concerns[:3] if c.strip()],
            "suggestions": [s.strip() for s in reviewer.suggestions[:3] if s.strip()],
        })
    if not any(r["verdict"] or r["strengths"] or r["concerns"] for r in reviewers):
        raise AIServiceError("Gemini returned an empty review. Please try again.")
    return {"reviewers": reviewers, "removed": removed}


def ats_report(checks, keyword_result=None, panel=None, job_title="") -> dict:
    sections = [{"heading": f"ATS checks: estimated score {ats_score(checks)}/100",
                 "table": [["Check", "Result", "Details", "How to improve"]] + [
                     [c["name"], c["status"].upper(), c["detail"], c["fix"] if c["status"] != PASS else ""]
                     for c in checks]}]
    if keyword_result:
        sections.append({"heading": f"Keyword match: {keyword_result['score']}% (estimate)",
                         "paragraphs": ["Found: " + (", ".join(keyword_result["matched"]) or "none"),
                                        "Partly found: " + (", ".join(keyword_result["partial"]) or "none"),
                                        "Missing: " + (", ".join(keyword_result["missing"]) or "none")]})
    for reviewer in (panel or {}).get("reviewers", []):
        sections.append({"heading": f"{reviewer['role']}: {reviewer['score']}/100 (AI estimate)",
                         "paragraphs": [reviewer["verdict"]],
                         "bullets": [f"Strength: {s}" for s in reviewer["strengths"]]
                         + [f"Concern: {c}" for c in reviewer["concerns"]]
                         + [f"Suggestion: {s}" for s in reviewer["suggestions"]]})
    return {"title": "ATS and HR Review", "subtitle": f"Target job: {job_title}" if job_title else "",
            "note": "All scores are estimates to help you improve. Real ATS software and recruiters differ.",
            "sections": sections}
