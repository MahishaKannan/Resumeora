"""
Download My Data and Upload My Data.

Resumeora has no database or login. Instead, the user can save
everything they typed as one .json file on their own computer and
load it again on a later visit.

What the file contains:
    {"app": "Resumeora", "format_version": 2, "saved_at": "...",
     "profile": {...the form...},
     "choices": {"resume_template": "...", "resume_style": "..."}}

Format 3 (client upgrade) adds an optional "extras" block with everything
else the user made in the app: colour theme, one-page setting, saved
profiles, job tracker, calendar events, version history, cover letter and
the target job. Files without extras are still written as format 2, and
files in format 1, 2 or 3 can all be loaded.

Safety rules:
- Export only copies the known form fields (through upgrade_profile),
  so the Gemini API key or anything else in the app can never end up
  in the file.
- Import never runs anything from the file. It is read as plain data,
  checked field by field, and rejected with a friendly message if it is
  damaged, too big, from another app, or contains unsafe links.
  A rejected file changes nothing.
"""

import json
from datetime import datetime, timezone

from utils.profile_model import (
    DEFAULT_STYLE,
    DEFAULT_TEMPLATE,
    ENTRY_LINK_FIELDS,
    LINK_LABELS,
    MAX_CERTIFICATIONS,
    MAX_EXPERIENCE,
    MAX_PROJECTS,
    MAX_RESEARCH,
    PERSONAL_LINK_FIELDS,
    PROFILE_VERSION,
    STYLE_NAMES,
    TEMPLATE_NAMES,
    upgrade_profile,
)
from utils.validators import link_problem, validate_profile

APP_NAME = "Resumeora"
FILE_FORMAT_VERSION = 3
MAX_EXTRA_TEXT = 10_000
MAX_SAVED_PROFILES = 10
RESUME_KEYS = {"style", "personal", "target_role", "summary", "education", "skills", "projects", "experience",
               "certifications", "certification_details", "research", "removed_statements",
               "missing_information", "target_job", "edited"}
MAX_FILE_BYTES = 1_000_000      # 1 MB is far more than any resume needs
MAX_TEXT_LENGTH = 5_000         # characters in one field
DOWNLOAD_FILE_NAME = "resumeora_my_data.json"
LIST_LIMITS = {
    "projects": MAX_PROJECTS,
    "experience": MAX_EXPERIENCE,
    "certifications": MAX_CERTIFICATIONS,
    "research": MAX_RESEARCH,
}


class DataImportError(Exception):
    """The uploaded file can't be used. The message is safe to show users."""


def export_data(profile: dict, template: str = DEFAULT_TEMPLATE, style: str = DEFAULT_STYLE,
                extras: dict | None = None) -> bytes:
    """Turn the saved form, choices and (optionally) everything else into the bytes of a .json file."""
    clean_profile, _ = upgrade_profile(profile)  # known fields only
    document = {
        "app": APP_NAME,
        "format_version": PROFILE_VERSION,
        "saved_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "profile": clean_profile,
        "choices": {
            "resume_template": template if template in TEMPLATE_NAMES else DEFAULT_TEMPLATE,
            "resume_style": style if style in STYLE_NAMES else DEFAULT_STYLE,
        },
    }
    extras = _clean_extras(extras or {}, [])
    if extras:
        document["format_version"] = FILE_FORMAT_VERSION
        document["extras"] = extras
    return json.dumps(document, indent=2, ensure_ascii=False).encode("utf-8")


def _strings(value: dict, fields) -> dict:
    return {f: str(value.get(f, "") if value.get(f) is not None else "")[:MAX_EXTRA_TEXT] for f in fields}


def _profile_ok(profile) -> dict | None:
    if not isinstance(profile, dict):
        return None
    clean, _ = upgrade_profile(profile)
    try:
        _check_links(clean)
    except DataImportError:
        return None
    return clean


def _clean_resume(resume) -> dict | None:
    if not isinstance(resume, dict):
        return None
    return {k: v for k, v in resume.items() if k in RESUME_KEYS}


def _clean_extras(extras: dict, notes: list[str]) -> dict:
    """Keep only known, valid extras. Anything unsafe is dropped with a note."""
    from services.calendar_service import EVENT_FIELDS, MAX_EVENTS, new_event, validate_event
    from services.cover_letter import LETTER_FIELDS
    from services.job_tracker import JOB_FIELDS, MAX_JOBS, new_job, validate_job
    from services.versions import MAX_VERSIONS
    from utils.profile_model import THEME_NAMES

    if not isinstance(extras, dict):
        return {}
    clean = {}
    if extras.get("theme") in THEME_NAMES:
        clean["theme"] = extras["theme"]
    if isinstance(extras.get("one_page"), bool):
        clean["one_page"] = extras["one_page"]
    profiles = extras.get("saved_profiles")
    if isinstance(profiles, dict):
        kept = {}
        for name, profile in list(profiles.items())[:MAX_SAVED_PROFILES]:
            ok = _profile_ok(profile)
            if ok is None:
                notes.append(f"Saved profile '{str(name)[:40]}' had an unsafe link and was skipped.")
            else:
                kept[str(name)[:60]] = ok
        if kept:
            clean["saved_profiles"] = kept
    jobs = []
    for job in (extras.get("jobs") or [])[:MAX_JOBS] if isinstance(extras.get("jobs"), list) else []:
        if isinstance(job, dict):
            job = new_job(**_strings(job, JOB_FIELDS))
            if validate_job(job):
                notes.append(f"A job ({job['company'][:40] or 'no company'}) had invalid details and was skipped.")
            else:
                jobs.append(job)
    if jobs:
        clean["jobs"] = jobs
    events = []
    for event in (extras.get("events") or [])[:MAX_EVENTS] if isinstance(extras.get("events"), list) else []:
        if isinstance(event, dict):
            event = new_event(**_strings(event, EVENT_FIELDS))
            if validate_event(event):
                notes.append("A calendar event had invalid details and was skipped.")
            else:
                events.append(event)
    if events:
        clean["events"] = events
    versions = []
    for version in (extras.get("versions") or [])[:MAX_VERSIONS] if isinstance(extras.get("versions"), list) else []:
        if isinstance(version, dict) and _profile_ok(version.get("profile")) is not None:
            versions.append({"id": str(version.get("id", ""))[:20] or f"v{len(versions)}",
                             "label": str(version.get("label", "Version"))[:80],
                             "saved_at": str(version.get("saved_at", ""))[:25],
                             "profile": _profile_ok(version["profile"]),
                             "resume": _clean_resume(version.get("resume"))})
    if versions:
        clean["versions"] = versions
    if isinstance(extras.get("cover_letter"), dict):
        clean["cover_letter"] = _strings(extras["cover_letter"], LETTER_FIELDS)
    if isinstance(extras.get("target_job"), dict):
        clean["target_job"] = _strings(extras["target_job"], ["title", "company", "description"])
    return clean


def _check_text_lengths(value, where: str = "") -> None:
    """Reject any single text that is unreasonably long."""
    if isinstance(value, str) and len(value) > MAX_TEXT_LENGTH:
        raise DataImportError(f"The file has a field that is too long{where}. Nothing was changed.")
    if isinstance(value, dict):
        for item in value.values():
            _check_text_lengths(item, where)
    if isinstance(value, list):
        for item in value:
            _check_text_lengths(item, where)


def _check_links(profile: dict) -> None:
    """Reject the file if any link is unsafe (javascript:, data:, no domain...)."""
    for field in PERSONAL_LINK_FIELDS:
        url = profile["personal"][field]
        if url and link_problem(url):
            raise DataImportError(
                f"The {LINK_LABELS[field]} link in this file is not allowed: it {link_problem(url)}. "
                "Nothing was changed."
            )
    for section, fields in ENTRY_LINK_FIELDS.items():
        for number, entry in enumerate(profile[section], start=1):
            for field in fields:
                url = entry[field]
                if url and link_problem(url):
                    raise DataImportError(
                        f"A link in {section} entry {number} is not allowed: it {link_problem(url)}. "
                        "Nothing was changed."
                    )


def import_data(raw: bytes) -> tuple[dict, dict, list[str]]:
    """Read an uploaded file. Return (profile, choices, notes) or raise DataImportError."""
    profile, choices, _, notes = import_all(raw)
    return profile, choices, notes


def import_all(raw: bytes) -> tuple[dict, dict, dict, list[str]]:
    """Like import_data(), plus the format 3 extras (theme, tracker, calendar, versions...)."""
    if len(raw) > MAX_FILE_BYTES:
        raise DataImportError("This file is larger than 1 MB, so it can't be a Resumeora data file.")
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DataImportError(
            "This file is damaged or is not a Resumeora data file. Nothing was changed."
        ) from None

    if not isinstance(document, dict) or document.get("app") != APP_NAME \
            or not isinstance(document.get("profile"), dict):
        raise DataImportError(
            "This file was not made by Resumeora's Download My Data button. Nothing was changed."
        )
    version = document.get("format_version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1 or version > FILE_FORMAT_VERSION:
        raise DataImportError(
            "This file was made by a newer or unknown version of Resumeora. Nothing was changed."
        )

    _check_text_lengths(document["profile"])
    for section, limit in LIST_LIMITS.items():
        items = document["profile"].get(section)
        if isinstance(items, list) and len(items) > limit:
            raise DataImportError(
                f"The file has more than {limit} {section} entries. Nothing was changed."
            )

    profile, notes = upgrade_profile(document["profile"])
    _check_links(profile)

    errors = validate_profile(profile)
    if errors:
        raise DataImportError(
            "This file is missing details or has values that don't pass the form checks "
            f"(first problem: {errors[0]}) Nothing was changed."
        )

    raw_choices = document.get("choices") if isinstance(document.get("choices"), dict) else {}
    template = raw_choices.get("resume_template")
    style = raw_choices.get("resume_style")
    choices = {
        "resume_template": template if template in TEMPLATE_NAMES else DEFAULT_TEMPLATE,
        "resume_style": style if style in STYLE_NAMES else DEFAULT_STYLE,
    }
    extras = _clean_extras(document.get("extras") or {}, notes) if version >= 3 else {}
    return profile, choices, extras, notes
