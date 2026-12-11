"""
The shape of the saved resume data ("profile"), in one place.

Version 1 (until Phase 2) had these sections:
    personal, career, education, skills, projects, experience, certifications
Version 2 (Phase 3) keeps every one of those fields with the same name and
ADDS new ones:
    personal.headline, personal.leetcode, personal.portfolio
    projects[].technologies, projects[].github_url, projects[].demo_url
    certifications[] as {name, issuer, date, url}  (was plain text lines)
    research[] as {title, venue, year, summary, url}  (new section)

upgrade_profile() turns data in ANY older format into version 2:
- missing new fields start empty;
- certificates saved as plain text become entries with the name filled in;
- links saved as http:// are changed to https://;
- unknown keys are dropped, so nothing unexpected (like a secret) is kept.
Nothing the user typed is ever lost.
"""

import copy

PROFILE_VERSION = 2

MAX_PROJECTS = 8
MAX_EXPERIENCE = 5
MAX_CERTIFICATIONS = 8
MAX_RESEARCH = 5

# The five resume layouts, seven colour themes and two writing styles.
TEMPLATE_NAMES = ["Classic ATS", "Modern Professional", "Minimal Elegant", "Creative Professional",
                  "Executive Timeline"]
# "Template colours" keeps each layout's own colours; the other seven recolour it.
THEME_NAMES = ["Template colours", "Midnight Violet", "Ocean Blue", "Emerald Green", "Crimson Red",
               "Slate Graphite", "Amber Gold", "Teal Lagoon"]
DEFAULT_THEME = "Template colours"
STYLE_NAMES = ["Professional", "Impressive"]
DEFAULT_TEMPLATE = "Classic ATS"
DEFAULT_STYLE = "Professional"

# Every text field of each section, in form order.
PERSONAL_FIELDS = ["name", "headline", "email", "phone", "location",
                   "linkedin", "github", "leetcode", "portfolio"]
CAREER_FIELDS = ["target_role", "objective"]
EDUCATION_FIELDS = ["degree", "college", "graduation_year", "cgpa"]
PROJECT_FIELDS = ["name", "description", "technologies", "github_url", "demo_url"]
EXPERIENCE_FIELDS = ["role", "company", "duration", "description"]
CERTIFICATION_FIELDS = ["name", "issuer", "date", "url"]
RESEARCH_FIELDS = ["title", "venue", "year", "summary", "url"]

# Link fields: personal ones by name, and the link field inside list entries.
PERSONAL_LINK_FIELDS = ["linkedin", "github", "leetcode", "portfolio"]
ENTRY_LINK_FIELDS = {
    "projects": ["github_url", "demo_url"],
    "certifications": ["url"],
    "research": ["url"],
}

LINK_LABELS = {
    "linkedin": "LinkedIn", "github": "GitHub", "leetcode": "LeetCode", "portfolio": "Portfolio",
    "github_url": "GitHub repository", "demo_url": "Live demo", "url": "Link",
}


def empty_profile() -> dict:
    """A version 2 profile with every field empty."""
    return {
        "personal": {field: "" for field in PERSONAL_FIELDS},
        "career": {field: "" for field in CAREER_FIELDS},
        "education": {field: "" for field in EDUCATION_FIELDS},
        "skills": {"technical": [], "soft": []},
        "projects": [],
        "experience": [],
        "certifications": [],
        "research": [],
    }


def _text(value) -> str:
    """Turn a saved value into clean text. Numbers (e.g. a year saved as 2027) become text."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return ""
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return value.strip()
    return ""


def _section(data: dict, name: str, fields: list[str]) -> dict:
    source = data.get(name) if isinstance(data.get(name), dict) else {}
    return {field: _text(source.get(field)) for field in fields}


def _entries(items, fields: list[str]) -> list[dict]:
    """Copy list entries field by field; entries with nothing typed are dropped."""
    result = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        entry = {field: _text(item.get(field)) for field in fields}
        if any(entry.values()):
            result.append(entry)
    return result


def _certifications(items) -> list[dict]:
    """Version 1 saved certificates as text lines; version 2 uses entries."""
    result = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, str):
            if item.strip():
                result.append({"name": item.strip(), "issuer": "", "date": "", "url": ""})
        elif isinstance(item, dict):
            entry = {field: _text(item.get(field)) for field in CERTIFICATION_FIELDS}
            if any(entry.values()):
                result.append(entry)
    return result


def _skill_list(items) -> list[str]:
    return [item.strip() for item in items if isinstance(item, str) and item.strip()] \
        if isinstance(items, list) else []


def upgrade_link(url: str) -> str:
    """Change an old http:// link to https://. Other text is returned unchanged."""
    if url[:7].lower() == "http://":
        return "https://" + url[7:]
    return url


def upgrade_profile(data: dict) -> tuple[dict, list[str]]:
    """Return (version 2 profile, list of notes about what was upgraded).

    Works for version 1 data, version 2 data and partly filled data.
    The input is never changed.
    """
    data = copy.deepcopy(data) if isinstance(data, dict) else {}
    notes: list[str] = []

    skills = data.get("skills") if isinstance(data.get("skills"), dict) else {}
    profile = {
        "personal": _section(data, "personal", PERSONAL_FIELDS),
        "career": _section(data, "career", CAREER_FIELDS),
        "education": _section(data, "education", EDUCATION_FIELDS),
        "skills": {
            "technical": _skill_list(skills.get("technical")),
            "soft": _skill_list(skills.get("soft")),
        },
        "projects": _entries(data.get("projects"), PROJECT_FIELDS),
        "experience": _entries(data.get("experience"), EXPERIENCE_FIELDS),
        "certifications": _certifications(data.get("certifications")),
        "research": _entries(data.get("research"), RESEARCH_FIELDS),
    }

    old_certs = data.get("certifications")
    if isinstance(old_certs, list) and any(isinstance(c, str) and c.strip() for c in old_certs):
        notes.append("Certificates saved as plain text were turned into entries. "
                     "You can now add the issuer, date and link.")

    for field in PERSONAL_LINK_FIELDS:
        old = profile["personal"][field]
        new = upgrade_link(old)
        if new != old:
            profile["personal"][field] = new
            notes.append(f"{LINK_LABELS[field]} link changed from http:// to https://.")
    for section, fields in ENTRY_LINK_FIELDS.items():
        for number, entry in enumerate(profile[section], start=1):
            for field in fields:
                new = upgrade_link(entry[field])
                if new != entry[field]:
                    entry[field] = new
                    notes.append(f"{section.capitalize()} {number}: link changed from http:// to https://.")

    return profile, notes


def certification_label(certification) -> str:
    """One line of text for a certificate, e.g. 'Python Basics - Coursera (2025)'.

    Accepts the old text format and the new entry format, so the resume
    generator works with both until Phase 4 adds full certificate support.
    """
    if isinstance(certification, str):
        return certification
    text = certification.get("name", "")
    if certification.get("issuer"):
        text += f" - {certification['issuer']}"
    if certification.get("date"):
        text += f" ({certification['date']})"
    return text
