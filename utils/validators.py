"""
Checks for the user information form.

Each small function checks one kind of value and returns True or False.
validate_profile() runs all the checks and returns a list of error
messages. An empty list means everything is valid.
"""

import re
from datetime import date
from urllib.parse import urlsplit

# A simple pattern: something@something.something (no spaces).
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")

# Digits, spaces, dashes, brackets and an optional + at the start.
PHONE_PATTERN = re.compile(r"^\+?[\d\s\-()]+$")


def is_valid_email(email: str) -> bool:
    """Return True if the email looks like name@example.com."""
    return bool(EMAIL_PATTERN.match(email))


def is_valid_phone(phone: str) -> bool:
    """Return True if the phone number has allowed characters and 7-15 digits."""
    if not PHONE_PATTERN.match(phone):
        return False
    digit_count = sum(character.isdigit() for character in phone)
    return 7 <= digit_count <= 15


def link_problem(url: str, required_domain: str = "") -> str:
    """Check one link. Return "" if it is safe, or a short reason if not.

    The one link rule for the whole app:
    - it must start with https:// (http:// is not secure);
    - javascript:, data:, file:, mailto: and every other kind is rejected;
    - it must have a real domain (like github.com) and no spaces;
    - if required_domain is given, the link must be on that site.
    """
    url = url.strip()
    if any(character.isspace() for character in url):
        return "must not contain spaces"
    lowered = url.lower()
    if lowered.startswith("http://"):
        return "must start with https:// (http:// is not secure)"
    if not lowered.startswith("https://"):
        return "must start with https://"
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return "is not a valid web address"
    if "." not in host or host.startswith(".") or host.endswith("."):
        return "needs a real web address, like https://example.com"
    if required_domain and not (host == required_domain or host.endswith("." + required_domain)):
        return f"must be on {required_domain}"
    return ""


def is_valid_url(url: str, required_domain: str = "") -> bool:
    """Return True if the link is a safe https:// link (on required_domain, if given)."""
    return link_problem(url, required_domain) == ""


def is_valid_cgpa(cgpa: str) -> bool:
    """Return True if CGPA is a number from 0 to 10."""
    try:
        return 0 <= float(cgpa) <= 10
    except ValueError:
        return False


def is_valid_year(year: str) -> bool:
    """Return True if the year is a 4-digit number from 1950 to 10 years ahead."""
    return year.isdigit() and 1950 <= int(year) <= date.today().year + 10


def validate_profile(profile: dict) -> list[str]:
    """Check the whole form and return a list of error messages."""
    errors = []
    personal = profile["personal"]
    career = profile["career"]
    education = profile["education"]
    skills = profile["skills"]

    # --- Required fields ---
    required_fields = {
        "Full name": personal["name"],
        "Email": personal["email"],
        "Phone number": personal["phone"],
        "Target job role": career["target_role"],
        "Degree": education["degree"],
        "College / University": education["college"],
        "Graduation year": education["graduation_year"],
    }
    for label, value in required_fields.items():
        if not value:
            errors.append(f"{label} is required.")

    if not skills["technical"]:
        errors.append("Add at least one technical skill.")

    # --- Format checks (only when the field is filled in) ---
    if personal["email"] and not is_valid_email(personal["email"]):
        errors.append("Enter a valid email address, for example name@example.com.")

    if personal["phone"] and not is_valid_phone(personal["phone"]):
        errors.append("Enter a valid phone number (7 to 15 digits).")

    if personal["linkedin"] and not is_valid_url(personal["linkedin"], "linkedin.com"):
        errors.append("LinkedIn link should look like https://www.linkedin.com/in/your-name.")

    if personal["github"] and not is_valid_url(personal["github"], "github.com"):
        errors.append("GitHub link should look like https://github.com/your-username.")

    if personal.get("leetcode") and not is_valid_url(personal["leetcode"], "leetcode.com"):
        errors.append("LeetCode link should look like https://leetcode.com/u/your-username.")

    if personal.get("portfolio") and not is_valid_url(personal["portfolio"]):
        errors.append(f"Portfolio link {link_problem(personal['portfolio'])}.")

    if education["graduation_year"] and not is_valid_year(education["graduation_year"]):
        errors.append("Enter a valid 4-digit graduation year.")

    if education["cgpa"] and not is_valid_cgpa(education["cgpa"]):
        errors.append("CGPA must be a number between 0 and 10.")

    # --- Projects: a name needs a description, and the other way round ---
    for number, project in enumerate(profile["projects"], start=1):
        typed_something = any(value for value in project.values())
        if typed_something and not (project["name"] and project["description"]):
            errors.append(f"Project {number}: fill in both the name and the description.")
        if project.get("github_url") and not is_valid_url(project["github_url"], "github.com"):
            errors.append(f"Project {number}: GitHub link should look like https://github.com/you/project.")
        if project.get("demo_url") and not is_valid_url(project["demo_url"]):
            errors.append(f"Project {number}: live demo link {link_problem(project['demo_url'])}.")

    # --- Experience: role and company go together ---
    for number, job in enumerate(profile["experience"], start=1):
        filled = any(job.values())
        if filled and not (job["role"] and job["company"]):
            errors.append(f"Experience {number}: role and company are required.")

    # --- Certificates (new in Phase 3): a name is required; the link must be safe ---
    for number, cert in enumerate(profile.get("certifications", []), start=1):
        if isinstance(cert, str):
            continue  # older format: a plain line of text
        if any(cert.values()) and not cert.get("name"):
            errors.append(f"Certificate {number}: add the certificate name.")
        if cert.get("url") and not is_valid_url(cert["url"]):
            errors.append(f"Certificate {number}: link {link_problem(cert['url'])}.")

    # --- Research papers (new in Phase 3): a title is required; year and link checked ---
    for number, paper in enumerate(profile.get("research", []), start=1):
        if any(paper.values()) and not paper.get("title"):
            errors.append(f"Research paper {number}: add the paper title.")
        if paper.get("year") and not is_valid_year(paper["year"]):
            errors.append(f"Research paper {number}: enter a valid 4-digit year.")
        if paper.get("url") and not is_valid_url(paper["url"]):
            errors.append(f"Research paper {number}: link {link_problem(paper['url'])}.")

    return errors


# Which editor tab each error belongs to, so messages can say where to look.
# Seven tabs since the client upgrade (was five).
TAB_PERSONAL = "Personal & links"
TAB_CAREER = "Career"
TAB_EDUCATION = "Education"
TAB_SKILLS = "Skills"
TAB_PROJECTS = "Projects"
TAB_EXPERIENCE = "Experience"
TAB_CREDENTIALS = "Certificates & research"
TAB_PROFILE = TAB_PERSONAL  # older name, kept for code that imports it
EDITOR_TABS = [TAB_PERSONAL, TAB_CAREER, TAB_EDUCATION, TAB_SKILLS, TAB_PROJECTS, TAB_EXPERIENCE, TAB_CREDENTIALS]

_TAB_BY_START = [
    ("Project ", TAB_PROJECTS),
    ("Experience ", TAB_EXPERIENCE),
    ("Certificate ", TAB_CREDENTIALS),
    ("Research paper ", TAB_CREDENTIALS),
    ("Target job role", TAB_CAREER),
    ("Degree", TAB_EDUCATION),
    ("College", TAB_EDUCATION),
    ("Graduation year", TAB_EDUCATION),
    ("Enter a valid 4-digit graduation year", TAB_EDUCATION),
    ("CGPA", TAB_EDUCATION),
    ("Add at least one technical skill", TAB_SKILLS),
]


def tab_for_error(message: str) -> str:
    """Return the name of the editor tab where this error can be fixed."""
    for start, tab in _TAB_BY_START:
        if message.startswith(start):
            return tab
    return TAB_PERSONAL
