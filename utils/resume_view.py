"""
Turns a generated resume into a simple, display-ready structure.

The preview (HTML), the PDF and the Word file all read this structure,
so the three always show the same sections, text and links.

Link safety, in one place:
- a web link is only included if it passes the https:// link rule
  (GitHub, LinkedIn and LeetCode links must also be on their own site);
- the email link (mailto:) is built here from a valid email address;
- anything else is shown as plain text without a link.
"""

from urllib.parse import quote

from utils.validators import is_valid_email, is_valid_url

# (field, label, site the link must be on)
PROFILE_LINKS = [
    ("linkedin", "LinkedIn", "linkedin.com"),
    ("github", "GitHub", "github.com"),
    ("leetcode", "LeetCode", "leetcode.com"),
    ("portfolio", "Portfolio", ""),
]


def safe_link(url: str, domain: str = "") -> str:
    """Return the link if it is safe to make clickable, otherwise ""."""
    url = (url or "").strip()
    return url if url and is_valid_url(url, domain) else ""


def short_url(url: str) -> str:
    """Show a link without https:// and without a trailing slash."""
    return url.split("://", 1)[-1].rstrip("/")


def _contacts(personal: dict) -> list[dict]:
    """Contact items in order: {kind, label, text, href}. href is "" for plain text."""
    items = []
    email = personal.get("email", "")
    if email:
        href = "mailto:" + quote(email, safe="@.+-_") if is_valid_email(email) else ""
        items.append({"kind": "email", "label": "Email", "text": email, "href": href})
    for field, label in [("phone", "Phone"), ("location", "Location")]:
        if personal.get(field):
            items.append({"kind": field, "label": label, "text": personal[field], "href": ""})
    for field, label, domain in PROFILE_LINKS:
        href = safe_link(personal.get(field, ""), domain)
        if href:
            items.append({"kind": field, "label": label, "text": short_url(href), "href": href})
    return items


def build_view(resume: dict) -> dict:
    """Return everything a template needs, already checked and in order."""
    personal = resume.get("personal", {})
    education = resume.get("education", {})
    skills = resume.get("skills", {})

    projects = []
    for project in resume.get("projects", []):
        links = []
        if safe_link(project.get("github_url", "")):
            links.append({"label": "GitHub", "href": project["github_url"].strip()})
        if safe_link(project.get("demo_url", "")):
            links.append({"label": "Live demo", "href": project["demo_url"].strip()})
        projects.append({
            "name": project.get("name", ""),
            "technologies": project.get("technologies", ""),
            "bullets": list(project.get("bullets", [])),
            "links": links,
        })

    experience = [
        {"role": job.get("role", ""), "company": job.get("company", ""),
         "duration": job.get("duration", ""), "bullets": list(job.get("bullets", []))}
        for job in resume.get("experience", [])
    ]

    # Newer resumes carry the full certificate entries; older ones only labels.
    certificates = []
    details = resume.get("certification_details")
    if details:
        for cert in details:
            meta = " · ".join(part for part in [cert.get("issuer", ""), cert.get("date", "")] if part)
            certificates.append({"name": cert.get("name", ""), "meta": meta,
                                 "href": safe_link(cert.get("url", ""))})
    else:
        certificates = [{"name": label, "meta": "", "href": ""}
                        for label in resume.get("certifications", [])]

    research = []
    for paper in resume.get("research", []):
        meta = " · ".join(part for part in [paper.get("venue", ""), paper.get("year", "")] if part)
        research.append({"title": paper.get("title", ""), "meta": meta,
                         "summary": paper.get("summary", ""), "href": safe_link(paper.get("url", ""))})

    education_line = ", ".join(p for p in [education.get("degree", ""), education.get("college", "")] if p)
    education_meta = " · ".join(p for p in [
        education.get("graduation_year", ""),
        f"CGPA {education['cgpa']}" if education.get("cgpa") else "",
    ] if p)

    return {
        "style": resume.get("style", "Professional"),
        "name": personal.get("name", ""),
        "headline": personal.get("headline", ""),
        "target_role": resume.get("target_role", ""),
        "contacts": _contacts(personal),
        "summary": resume.get("summary", ""),
        "degree": education.get("degree", ""),
        "college": education.get("college", ""),
        "education_line": education_line,
        "education_meta": education_meta,
        "technical_skills": list(skills.get("technical", [])),
        "soft_skills": list(skills.get("soft", [])),
        "projects": projects,
        "experience": experience,
        "certificates": certificates,
        "research": research,
    }
