"""
Version History (instant, no AI): save snapshots of your details and
resume, restore one, or compare two.

A version is {"id", "label", "saved_at", "profile", "resume"}. Versions
live in st.session_state["rz_versions"] for this visit and are included
in Download My Data. Comparing uses Python's difflib on a plain-text
view of each version, so changes are shown line by line.
"""

import copy
import difflib
import uuid
from datetime import datetime

from services.report_export import resume_txt
from services.resume_generator import draft_resume
from utils.profile_model import upgrade_profile

MAX_VERSIONS = 30


def make_version(profile: dict, resume: dict | None, label: str = "") -> dict:
    now = datetime.now()
    full, _ = upgrade_profile(profile)
    return {"id": uuid.uuid4().hex[:10], "label": (label or "").strip()[:80] or f"Version {now:%d %b %H:%M}",
            "saved_at": now.strftime("%Y-%m-%d %H:%M:%S"), "profile": full,
            "resume": copy.deepcopy(resume) if resume else None}


def add_version(versions: list[dict], version: dict) -> list[dict]:
    """Newest first; the oldest are dropped beyond MAX_VERSIONS.

    If the name is already used, " (2)", " (3)"... is added so versions stay easy to tell apart.
    """
    names = {v.get("label") for v in versions}
    base, n = version["label"], 2
    while version["label"] in names:
        version = {**version, "label": f"{base} ({n})"}
        n += 1
    return ([version] + list(versions))[:MAX_VERSIONS]


def version_text(version: dict) -> list[str]:
    resume = version.get("resume") or draft_resume(version["profile"])
    return resume_txt(resume).decode("utf-8").splitlines()


def compare(old: dict, new: dict) -> dict:
    """{"added": [...], "removed": [...], "diff": [...unified lines], "same": bool}."""
    a, b = version_text(old), version_text(new)
    diff = list(difflib.unified_diff(a, b, fromfile=old["label"], tofile=new["label"], lineterm="", n=1))
    added = [line[1:] for line in diff if line.startswith("+") and not line.startswith("+++")]
    removed = [line[1:] for line in diff if line.startswith("-") and not line.startswith("---")]
    return {"added": added, "removed": removed, "diff": diff, "same": not added and not removed}


def changed_sections(old: dict, new: dict) -> list[str]:
    a, b = old["profile"], new["profile"]
    names = {"personal": "Personal details", "career": "Career", "education": "Education", "skills": "Skills",
             "projects": "Projects", "experience": "Experience", "certifications": "Certifications",
             "research": "Research"}
    result = [label for key, label in names.items() if a.get(key) != b.get(key)]
    if (old.get("resume") or {}).get("summary") != (new.get("resume") or {}).get("summary"):
        result.append("AI resume text")
    return result
