"""
Profile strength and completion (instant, no AI).

Each part of the profile earns points. The total (0-100) is shown as the
profile strength, with the most useful next steps as tips. It measures
completeness, not quality or how good a candidate is.
"""

from utils.profile_model import upgrade_profile
from utils.validators import is_valid_email

# (points, check, tip)
CHECKS = [
    (8, lambda p: bool(p["personal"]["name"]), "Add your full name."),
    (8, lambda p: is_valid_email(p["personal"]["email"]), "Add a valid email address."),
    (6, lambda p: bool(p["personal"]["phone"]), "Add your phone number."),
    (3, lambda p: bool(p["personal"]["location"]), "Add your city and country."),
    (4, lambda p: bool(p["personal"]["headline"]), "Add a short headline, e.g. 'Final-year CSE student'."),
    (6, lambda p: bool(p["personal"]["linkedin"]), "Add your LinkedIn link."),
    (4, lambda p: bool(p["personal"]["github"] or p["personal"]["portfolio"]),
     "Add a GitHub or portfolio link so employers can see your work."),
    (8, lambda p: bool(p["career"]["target_role"]), "Add the job role you are targeting."),
    (7, lambda p: len(p["career"]["objective"].split()) >= 15,
     "Write a 2-3 sentence career objective (at least 15 words)."),
    (9, lambda p: all(p["education"][f] for f in ("degree", "college", "graduation_year")),
     "Complete your education: degree, college and graduation year."),
    (7, lambda p: len(p["skills"]["technical"]) >= 5, "List at least 5 technical skills."),
    (3, lambda p: len(p["skills"]["soft"]) >= 2, "Add at least 2 soft skills."),
    (10, lambda p: len([x for x in p["projects"] if x["description"]]) >= 2,
     "Describe at least 2 projects."),
    (3, lambda p: any(x["github_url"] or x["demo_url"] for x in p["projects"]),
     "Add a GitHub or demo link to a project."),
    (8, lambda p: any(x["description"] for x in p["experience"]),
     "Add an internship, job or volunteer role with what you did."),
    (4, lambda p: bool(p["certifications"]), "Add a certificate or course you completed."),
    (2, lambda p: bool(p["research"]) or bool(p["certifications"]),
     "Optional: add research papers or more certificates."),
]
assert sum(points for points, _, _ in CHECKS) == 100

SECTIONS = {
    "Personal": ["name", "email", "phone"],
    "Career": ["target_role", "objective"],
    "Education": ["degree", "college", "graduation_year"],
}


def profile_strength(profile: dict) -> dict:
    """{"score": 0-100, "level", "tips": [...], "done": n, "total": n}."""
    full, _ = upgrade_profile(profile or {})
    score, tips, done = 0, [], 0
    for points, check, tip in CHECKS:
        try:
            ok = check(full)
        except (KeyError, TypeError):
            ok = False
        if ok:
            score += points
            done += 1
        else:
            tips.append(tip)
    level = "Excellent" if score >= 90 else "Strong" if score >= 75 else "Good" if score >= 55 \
        else "Getting there" if score >= 30 else "Just started"
    return {"score": score, "level": level, "tips": tips, "done": done, "total": len(CHECKS)}


def section_completion(profile: dict) -> dict:
    """Completion of each editor section, 0-100, for the dashboard."""
    full, _ = upgrade_profile(profile or {})
    personal = sum(bool(full["personal"][f]) for f in ("name", "email", "phone", "location", "headline")) / 5
    links = sum(bool(full["personal"][f]) for f in ("linkedin", "github", "leetcode", "portfolio")) / 4
    career = sum(bool(full["career"][f]) for f in ("target_role", "objective")) / 2
    education = sum(bool(full["education"][f]) for f in ("degree", "college", "graduation_year", "cgpa")) / 4
    skills = min(1.0, len(full["skills"]["technical"]) / 5)
    projects = min(1.0, len(full["projects"]) / 2)
    experience = 1.0 if full["experience"] else 0.0
    extras = 1.0 if (full["certifications"] or full["research"]) else 0.0
    values = {"Personal": personal, "Links": links, "Career": career, "Education": education,
              "Skills": skills, "Projects": projects, "Experience": experience,
              "Certifications & research": extras}
    return {k: round(v * 100) for k, v in values.items()}
