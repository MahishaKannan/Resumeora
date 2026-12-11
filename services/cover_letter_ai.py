"""
AI cover letter writer.

Gemini drafts the opening, main paragraph(s) and closing for a specific
job, in the chosen tone and length, highlighting the projects, roles or
skills the user selected. The draft only fills the editable letter boxes:
the user reviews and changes it before downloading.

Facts: every sentence is checked against the user's profile plus the
company name, job title and hiring manager they typed. Sentences with a
number, tool or achievement that isn't in those details are removed and
listed, so the letter never claims anything the user didn't give.
"""

from pydantic import BaseModel, Field

from services import fact_checker
from services.ai_service import AIServiceError
from services.ai_tasks import ask, check_paragraph, profile_for_ai, trim

TONES = {"Professional": "formal, polite and clear",
         "Enthusiastic": "warm and energetic, showing genuine interest",
         "Confident": "direct and self-assured, without exaggeration",
         "Friendly": "approachable and natural, still professional"}
LENGTHS = {"Short": (150, 220), "Medium": (250, 350), "Long": (350, 450)}


class LetterDraft(BaseModel):
    opening: str = ""
    body: list[str] = Field(default_factory=list)
    closing: str = ""


def highlight_options(profile: dict) -> list[str]:
    """Things the user can choose to highlight: projects, roles, top skills, certificates."""
    options = [f"Project: {p['name']}" for p in profile.get("projects", []) if p.get("name")]
    options += [f"Experience: {e['role']} at {e['company']}" for e in profile.get("experience", [])
                if e.get("role") and e.get("company")]
    options += [f"Skill: {s}" for s in profile.get("skills", {}).get("technical", [])[:10]]
    for cert in profile.get("certifications", []):
        name = cert.get("name", "") if isinstance(cert, dict) else str(cert)
        if name:
            options.append(f"Certificate: {name}")
    return options


def generate_letter(profile: dict, job: dict, tone: str = "Professional", length: str = "Medium",
                    highlights: list[str] | None = None, ai_call=None) -> dict:
    """Return {"opening", "body", "closing", "removed", "words"}.

    `job` holds company, role, manager and job_description.
    """
    tone = tone if tone in TONES else "Professional"
    length = length if length in LENGTHS else "Medium"
    low, high = LENGTHS[length]
    if not job.get("company") or not job.get("role"):
        raise ValueError("Add the company name and job title first.")
    task = (f"Write a cover letter for the candidate applying for the job. Tone: {TONES[tone]}. "
            f"Total length: {low}-{high} words. Return an 'opening' paragraph (the role and why it interests "
            "them), 1-3 'body' paragraphs (why they fit, using their real projects, experience and skills, "
            "especially the 'highlights') and a 'closing' paragraph (thanks and a next step). Do not include "
            "the greeting, sign-off, addresses or the candidate's name: those are added automatically. "
            "Do not claim skills from the job description that the candidate does not list.")
    data = {"candidate": profile_for_ai(profile), "highlights": highlights or [],
            "job": {"company": job.get("company", ""), "job_title": job.get("role", ""),
                    "hiring_manager": job.get("manager", ""),
                    "job_description": trim(job.get("job_description", ""))}}
    draft = ask(data, task, LetterDraft, ai_call)
    allowed = (fact_checker.collect_user_text(profile) + " "
               + " ".join([job.get("company", ""), job.get("role", ""), job.get("manager", "")]).lower())
    removed = []

    def checked(text):
        kept, gone = check_paragraph(" ".join(str(text).split()), allowed)
        removed.extend(gone)
        return kept

    opening = checked(draft.opening)
    body = "\n\n".join(p for p in (checked(x) for x in draft.body[:3]) if p)
    closing = checked(draft.closing)
    if not body:
        raise AIServiceError("Gemini's draft didn't pass the fact check. Add more detail to your projects "
                             "or experience and try again.")
    words = sum(len(x.split()) for x in (opening, body, closing))
    return {"opening": opening, "body": body, "closing": closing, "removed": removed, "words": words}
