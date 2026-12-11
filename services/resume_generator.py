"""
Builds the final resume from the user's form plus Gemini's wording.

The key safety ideas:
- FACTS (name, headline, contact details, every link, degree, college,
  CGPA, skills, project names and technologies, job roles, companies,
  dates, certificates, research titles, venues and years) are COPIED
  from the form by this code. Whatever Gemini returns for them is ignored.
- Gemini only provides WORDING: the summary, project and experience
  bullets, and a one-line summary per research paper.
- Two writing styles (Phase 4): Professional and Impressive. Only
  Gemini's instructions differ; the facts and checks are identical.
- Up to 4 bullets per entry. The code cuts extra bullets and never
  adds bullets to reach a number.
- Every sentence Gemini writes is fact-checked (see fact_checker.py).
  Achievement words are checked against the SAME entry only.
- If any AI sentence in a project, job or research entry fails a check,
  that WHOLE entry falls back to the user's original description.
  The summary keeps sentence-by-sentence removal and falls back to the
  career objective if nothing is left.
- The original form data is never changed (we work on copies).

The fact checker is a safety net, not a guarantee: the user must still
review the preview before using the resume.

generate_resume() receives the AI function as a parameter (ai_call).
The app passes the real Gemini function, and the tests pass a fake one,
so tests run without internet and without using the API.
"""

import copy
from typing import Callable

from pydantic import ValidationError

from services import fact_checker
from services.prompts import build_resume_prompt, build_system_instruction
from services.keywords import extract_keywords, keyword_match, profile_text, resume_text
from services.profile_strength import profile_strength
from services.resume_schema import AIResumeContent
from utils.profile_model import DEFAULT_STYLE, STYLE_NAMES, certification_label, upgrade_profile

MAX_BULLETS = 4
MAX_BULLET_LENGTH = 300
MAX_SUMMARY_LENGTH = 800
MAX_RESEARCH_SUMMARY_LENGTH = 300


class ResumeGenerationError(Exception):
    """Gemini's answer could not be used. The message is safe to show users."""


def parse_ai_response(raw_json: str) -> AIResumeContent:
    """Check that Gemini's answer has the right shape, or raise an error."""
    try:
        return AIResumeContent.model_validate_json(raw_json)
    except ValidationError as error:
        raise ResumeGenerationError(
            "Gemini returned an incomplete or invalid answer. Please try again."
        ) from error


def _tidy(bullet: str) -> str:
    """Remove bullet symbols and spaces that Gemini sometimes adds."""
    return str(bullet).strip().lstrip("•-* ").strip()


def _check_entry_bullets(bullets: list[str], user_text: str, scope: str,
                         removed: list[str]) -> list[str] | None:
    """Check one entry's bullets.

    Returns the tidy bullets (at most MAX_BULLETS, never padded), or None
    if any bullet fails a check, which means the whole entry must use
    the user's original description instead.
    """
    tidy = [b for b in (_tidy(b) for b in bullets) if b][:MAX_BULLETS]
    failed = False
    for bullet in tidy:
        if len(bullet) > MAX_BULLET_LENGTH:
            removed.append(f'"{bullet[:80]}..." (too long)')
            failed = True
            continue
        reasons = fact_checker.check_sentence(bullet, user_text, scope)
        if reasons:
            removed.append(f'"{bullet}" ({"; ".join(reasons)})')
            failed = True
    return None if failed else tidy


def _entry_bullets(ai_bullets: list[str], description: str, user_text: str, scope: str,
                   removed: list[str]) -> tuple[list[str], bool]:
    """Final bullets for one entry, and whether they were written by the AI."""
    fallback = [description] if description else []
    if not description:
        return [], False  # no description: no bullets rather than made-up ones
    checked = _check_entry_bullets(ai_bullets, user_text, scope, removed)
    if checked:
        return checked, True
    return fallback, False


def _clean_summary(summary: str, fallback: str, user_text: str, scope: str,
                   removed: list[str]) -> str:
    """Keep only summary sentences that pass the fact check."""
    summary = summary.strip()[:MAX_SUMMARY_LENGTH]
    kept = []
    for sentence in fact_checker.split_sentences(summary):
        reasons = fact_checker.check_sentence(sentence, user_text, scope)
        if reasons:
            removed.append(f'"{sentence}" ({"; ".join(reasons)})')
        else:
            kept.append(sentence)
    # If nothing usable is left, fall back to the user's own career objective.
    return " ".join(kept) if kept else fallback


def _by_index(items, field: str) -> dict:
    """Turn Gemini's list into {index: value}. The first entry for an index wins."""
    result = {}
    for item in items:
        result.setdefault(item.index, getattr(item, field))
    return result


def _clean_research_summary(text: str, fallback: str, user_text: str, scope: str,
                            removed: list[str]) -> tuple[str, bool]:
    """Keep Gemini's one-line paper summary only if every sentence passes the fact check."""
    text = text.strip()
    if not fallback:
        return "", False  # the user wrote no summary, so none is shown
    if not text:
        return fallback, False
    if len(text) > MAX_RESEARCH_SUMMARY_LENGTH:
        removed.append(f'"{text[:80]}..." (too long)')
        return fallback, False
    for sentence in fact_checker.split_sentences(text):
        reasons = fact_checker.check_sentence(sentence, user_text, scope)
        if reasons:
            removed.append(f'"{sentence}" ({"; ".join(reasons)})')
            return fallback, False
    return text, True


def build_resume(profile: dict, ai_content: AIResumeContent, style: str = DEFAULT_STYLE) -> dict:
    """Combine the form's facts with Gemini's checked wording."""
    facts = copy.deepcopy(profile)  # a separate copy, so the form data is never changed
    full, _ = upgrade_profile(profile)  # every Phase 3 field, even for older saved data
    user_text = fact_checker.collect_user_text(profile)
    removed: list[str] = []

    project_bullets = _by_index(ai_content.projects, "bullets")
    projects = []
    for i, project in enumerate(full["projects"]):
        scope = fact_checker.entry_text(project["name"], project["technologies"], project["description"])
        bullets, ai_written = _entry_bullets(
            project_bullets.get(i, []), project["description"], user_text, scope, removed
        )
        projects.append({
            "name": project["name"],                  # facts from the form
            "technologies": project["technologies"],
            "github_url": project["github_url"],
            "demo_url": project["demo_url"],
            "bullets": bullets,
            "ai_written": ai_written,
        })

    experience_bullets = _by_index(ai_content.experience, "bullets")
    experience = []
    for i, job in enumerate(facts["experience"]):
        scope = fact_checker.entry_text(job["role"], job["company"], job["duration"], job["description"])
        bullets, ai_written = _entry_bullets(
            experience_bullets.get(i, []), job["description"], user_text, scope, removed
        )
        experience.append({
            "role": job["role"],          # facts from the form
            "company": job["company"],
            "duration": job["duration"],
            "bullets": bullets,
            "ai_written": ai_written,
        })

    research_summaries = _by_index(ai_content.research, "summary")
    research = []
    for i, paper in enumerate(full["research"]):
        scope = fact_checker.entry_text(paper["title"], paper["venue"], paper["year"], paper["summary"])
        summary, ai_written = _clean_research_summary(
            research_summaries.get(i, ""), paper["summary"], user_text, scope, removed
        )
        research.append({
            "title": paper["title"],      # facts from the form
            "venue": paper["venue"],
            "year": paper["year"],
            "url": paper["url"],
            "summary": summary,
            "ai_written": ai_written,
        })

    summary_scope = fact_checker.entry_text(
        facts["career"]["objective"], facts["career"]["target_role"], full["personal"]["headline"]
    )
    summary = _clean_summary(
        ai_content.summary, facts["career"]["objective"], user_text, summary_scope, removed
    )

    return {
        "style": style if style in STYLE_NAMES else DEFAULT_STYLE,
        "personal": facts["personal"],
        "target_role": facts["career"]["target_role"],
        "summary": summary,
        "education": facts["education"],
        "skills": facts["skills"],
        "projects": projects,
        "experience": experience,
        # One line per certificate (as before), plus the full entries with links.
        "certifications": [certification_label(c) for c in facts["certifications"]],
        "certification_details": full["certifications"],
        "research": research,
        "removed_statements": removed,
    }


def job_keywords(profile: dict, job_description: str) -> dict:
    """Keywords of a job description that are / are not in the user's own details."""
    keywords = extract_keywords(job_description or "")
    result = keyword_match(profile_text(profile), keywords)
    return {"keywords": keywords, **result}


def missing_information(profile: dict) -> list[str]:
    """Instant notes on what is missing from the profile (no AI)."""
    return profile_strength(profile)["tips"][:6]


def generate_resume(profile: dict, ai_call: Callable[..., str], style: str = DEFAULT_STYLE,
                    job: dict | None = None) -> dict:
    """Ask the AI for wording in the chosen style, validate it, and build the final resume.

    `job` (optional) = {"title", "company", "description"}: the resume is then
    targeted at that job, using its keywords only where the user's facts match.
    """
    style = style if style in STYLE_NAMES else DEFAULT_STYLE
    job_info = None
    if job and (job.get("description") or "").strip():
        keywords = job_keywords(profile, job["description"])
        job_info = {**job, "matched": keywords["matched"] + keywords["partial"], "missing": keywords["missing"]}
    raw_json = ai_call(
        prompt=build_resume_prompt(profile, style, job_info),
        system_instruction=build_system_instruction(style),
        response_schema=AIResumeContent,
    )
    ai_content = parse_ai_response(raw_json)
    resume = build_resume(profile, ai_content, style)
    notes = [" ".join(str(n).split())[:200] for n in ai_content.missing_information[:5] if str(n).strip()]
    resume["missing_information"] = list(dict.fromkeys(notes + missing_information(profile)))[:8]
    if job_info:
        after = keyword_match(resume_text(resume), extract_keywords(job["description"]))
        resume["target_job"] = {"title": job.get("title", ""), "company": job.get("company", ""),
                                "keyword_score": after["score"], "matched": after["matched"],
                                "partial": after["partial"], "missing": after["missing"]}
    return resume


def draft_resume(profile: dict, style: str = DEFAULT_STYLE) -> dict:
    """A resume built only from the user's own words, with no AI at all.

    Used for the live preview while the user types, and whenever Gemini is
    not available. Each description sentence becomes one bullet; nothing is
    added or removed.
    """
    resume = build_resume(profile, AIResumeContent(), style)
    full, _ = upgrade_profile(profile)
    for entry, source in zip(resume["projects"], full["projects"]):
        entry["bullets"] = fact_checker.split_sentences(source["description"]) if source["description"] else []
    for entry, source in zip(resume["experience"], full["experience"]):
        entry["bullets"] = fact_checker.split_sentences(source["description"]) if source["description"] else []
    resume["draft"] = True
    return resume
