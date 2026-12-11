"""
The user information form, split into one function per section.

Each section function draws its fields and returns the values as a
dictionary. The `saved` argument holds data the user submitted earlier,
so the form is pre-filled when they come back to this page.

Phase 3: every field from before keeps its widget key. New fields were
added beside them: headline, LeetCode, portfolio, project technologies
and links, certificate entries and research papers.
"""

import streamlit as st

# The skill suggestion lists live in utils/skills.py so other files can use them.
from utils.skills import SOFT_SKILL_OPTIONS, TECHNICAL_SKILL_OPTIONS


def _seed(key: str, value) -> None:
    """Put the saved value into a widget's memory the first time it is drawn.

    Widgets are then created with only their key. This lets Upload My Data
    replace what the form shows (it writes new values under the same keys).
    """
    if key not in st.session_state:
        st.session_state[key] = value


def text_input(label: str, value: str, key: str, **options) -> str:
    """st.text_input, pre-filled from saved data through its key."""
    _seed(key, value)
    return st.text_input(label, key=key, **options)


def text_area(label: str, value: str, key: str, **options) -> str:
    """st.text_area, pre-filled from saved data through its key."""
    _seed(key, value)
    return st.text_area(label, key=key, **options)


def multiselect(label: str, options: list, default: list, key: str, **extra) -> list:
    """st.multiselect, pre-filled from saved data through its key."""
    _seed(key, list(default))
    return st.multiselect(label, options=options, key=key, **extra)


def _clean(text: str) -> str:
    """Remove extra spaces at the start and end."""
    return (text or "").strip()


def _section_header(icon: str, title: str, caption: str) -> None:
    """Show a styled section heading (see .form-section in styles.css)."""
    st.markdown(
        f'<div class="form-section"><h3>{icon} {title}</h3><p>{caption}</p></div>',
        unsafe_allow_html=True,
    )


def personal_details(saved: dict) -> dict:
    """Section 1: name, contact details and profile links."""
    _section_header("👤", "Personal Details", "Who you are and where you are based.")
    col1, col2 = st.columns(2)
    with col1:
        name = text_input("Full name *", value=saved.get("name", ""), key="name")
    with col2:
        headline = text_input(
            "Headline", value=saved.get("headline", ""), key="headline",
            placeholder="e.g. Final-year CSE student · Python and AI",
        )
    location = text_input(
        "Location", value=saved.get("location", ""), key="location",
        placeholder="Chennai, India",
    )

    _section_header("📞", "Contact", "How employers can reach you.")
    col1, col2 = st.columns(2)
    with col1:
        email = text_input(
            "Email *", value=saved.get("email", ""), key="email",
            placeholder="name@example.com",
        )
    with col2:
        phone = text_input(
            "Phone number *", value=saved.get("phone", ""), key="phone",
            placeholder="+91 98765 43210",
        )

    _section_header("🔗", "Profile Links", "Optional. Every link must start with https://")
    col1, col2 = st.columns(2)
    with col1:
        linkedin = text_input(
            "LinkedIn", value=saved.get("linkedin", ""), key="linkedin",
            placeholder="https://www.linkedin.com/in/your-name",
        )
        leetcode = text_input(
            "LeetCode", value=saved.get("leetcode", ""), key="leetcode",
            placeholder="https://leetcode.com/u/your-username",
        )
    with col2:
        github = text_input(
            "GitHub", value=saved.get("github", ""), key="github",
            placeholder="https://github.com/your-username",
        )
        portfolio = text_input(
            "Portfolio website", value=saved.get("portfolio", ""), key="portfolio",
            placeholder="https://your-portfolio.com",
        )
    return {
        "name": _clean(name),
        "headline": _clean(headline),
        "email": _clean(email),
        "phone": _clean(phone),
        "location": _clean(location),
        "linkedin": _clean(linkedin),
        "github": _clean(github),
        "leetcode": _clean(leetcode),
        "portfolio": _clean(portfolio),
    }


def career_details(saved: dict) -> dict:
    """Section 2: the job the user wants."""
    _section_header("🎯", "Career Details", "The role you are applying for.")
    target_role = text_input(
        "Target job role *", value=saved.get("target_role", ""), key="target_role",
        placeholder="e.g. Python Developer, Data Analyst",
    )
    objective = text_area(
        "Career objective or professional summary", value=saved.get("objective", ""), key="objective",
        placeholder="A short summary of your goals (2-3 sentences).",
        height=100,
    )
    return {"target_role": _clean(target_role), "objective": _clean(objective)}


def education_details(saved: dict) -> dict:
    """Section 3: highest qualification."""
    _section_header("🎓", "Education", "Your highest or current qualification.")
    col1, col2 = st.columns(2)
    with col1:
        degree = text_input(
            "Degree *", value=saved.get("degree", ""), key="degree",
            placeholder="e.g. B.Tech Computer Science",
        )
        graduation_year = text_input(
            "Graduation year *", value=saved.get("graduation_year", ""),
            key="graduation_year", placeholder="e.g. 2027", max_chars=4,
        )
    with col2:
        college = text_input(
            "College / University *", value=saved.get("college", ""), key="college",
        )
        cgpa = text_input(
            "CGPA (out of 10)", value=saved.get("cgpa", ""), key="cgpa",
            placeholder="e.g. 8.5",
        )
    return {
        "degree": _clean(degree),
        "college": _clean(college),
        "graduation_year": _clean(graduation_year),
        "cgpa": _clean(cgpa),
    }


def skills_details(saved: dict) -> dict:
    """Section 4: technical and soft skills."""
    _section_header("🛠️", "Skills", "Pick from the list or type your own and press Enter.")
    col1, col2 = st.columns(2)
    with col1:
        technical = multiselect(
            "Technical skills *",
            options=TECHNICAL_SKILL_OPTIONS,
            default=saved.get("technical", []),
            accept_new_options=True,
            key="technical_skills",
        )
    with col2:
        soft = multiselect(
            "Soft skills",
            options=SOFT_SKILL_OPTIONS,
            default=saved.get("soft", []),
            accept_new_options=True,
            key="soft_skills",
        )
    return {"technical": technical, "soft": soft}


def projects_details(saved: list, count: int) -> list[dict]:
    """Section 5: projects. `count` is how many project boxes to show."""
    _section_header("💡", "Projects", "Academic or personal projects you built.")
    projects = []
    for i in range(count):
        old = saved[i] if i < len(saved) else {}
        col1, col2 = st.columns(2)
        with col1:
            name = text_input(
                f"Project {i + 1} name", value=old.get("name", ""), key=f"project_name_{i}",
            )
        with col2:
            technologies = text_input(
                f"Project {i + 1} technologies", value=old.get("technologies", ""),
                key=f"project_tech_{i}", placeholder="e.g. Python, Streamlit, Gemini",
            )
        description = text_area(
            f"Project {i + 1} description", value=old.get("description", ""),
            key=f"project_description_{i}", height=90,
            placeholder="What it does, the tools you used and what you achieved.",
        )
        col1, col2 = st.columns(2)
        with col1:
            github_url = text_input(
                f"Project {i + 1} GitHub link", value=old.get("github_url", ""),
                key=f"project_github_{i}", placeholder="https://github.com/you/project",
            )
        with col2:
            demo_url = text_input(
                f"Project {i + 1} live demo link", value=old.get("demo_url", ""),
                key=f"project_demo_{i}", placeholder="https://your-project.streamlit.app",
            )
        project = {
            "name": _clean(name),
            "description": _clean(description),
            "technologies": _clean(technologies),
            "github_url": _clean(github_url),
            "demo_url": _clean(demo_url),
        }
        if any(project.values()):
            projects.append(project)
    return projects


def experience_details(saved: list, count: int) -> list[dict]:
    """Section 6: internships and jobs. `count` is how many boxes to show."""
    _section_header("💼", "Internship & Work Experience", "Leave blank if you have none yet.")
    experience = []
    for i in range(count):
        old = saved[i] if i < len(saved) else {}
        col1, col2, col3 = st.columns([2, 2, 1.3])
        with col1:
            role = text_input(
                f"Role {i + 1}", value=old.get("role", ""), key=f"exp_role_{i}",
                placeholder="e.g. Generative AI Intern",
            )
        with col2:
            company = text_input(
                f"Company {i + 1}", value=old.get("company", ""), key=f"exp_company_{i}",
            )
        with col3:
            duration = text_input(
                f"Duration {i + 1}", value=old.get("duration", ""), key=f"exp_duration_{i}",
                placeholder="Jun - Aug 2026",
            )
        description = text_area(
            f"What you did {i + 1}", value=old.get("description", ""),
            key=f"exp_description_{i}", height=90,
        )
        job = {
            "role": _clean(role),
            "company": _clean(company),
            "duration": _clean(duration),
            "description": _clean(description),
        }
        if any(job.values()):
            experience.append(job)
    return experience


def certifications_details(saved: list, count: int) -> list[dict]:
    """Section 7: certifications, one entry each (name, issuer, date, link).

    Before Phase 3 this was one text box (one certificate per line). Older
    saved certificates are turned into entries by utils/profile_model.py.
    """
    _section_header("🏅", "Certifications", "Courses and certificates you have completed.")
    if count == 0:
        st.caption("No certificates yet. To add one, set the number of certificates above to 1 or more.")
    certifications = []
    for i in range(count):
        old = saved[i] if i < len(saved) else {}
        col1, col2 = st.columns(2)
        with col1:
            name = text_input(
                f"Certificate {i + 1} name", value=old.get("name", ""), key=f"cert_name_{i}",
                placeholder="e.g. Python for Everybody",
            )
            date_text = text_input(
                f"Certificate {i + 1} date", value=old.get("date", ""), key=f"cert_date_{i}",
                placeholder="e.g. Mar 2026",
            )
        with col2:
            issuer = text_input(
                f"Certificate {i + 1} issuer", value=old.get("issuer", ""), key=f"cert_issuer_{i}",
                placeholder="e.g. Coursera",
            )
            url = text_input(
                f"Certificate {i + 1} link", value=old.get("url", ""), key=f"cert_url_{i}",
                placeholder="https://coursera.org/verify/...",
            )
        certification = {
            "name": _clean(name),
            "issuer": _clean(issuer),
            "date": _clean(date_text),
            "url": _clean(url),
        }
        if any(certification.values()):
            certifications.append(certification)
    return certifications


def research_details(saved: list, count: int) -> list[dict]:
    """Section 8: research papers (new in Phase 3)."""
    _section_header("🔬", "Research Papers", "Published, accepted or in-progress papers. Optional.")
    if count == 0:
        st.caption("No research papers yet. To add one, set the number of research papers above to 1 or more.")
    papers = []
    for i in range(count):
        old = saved[i] if i < len(saved) else {}
        col1, col2, col3 = st.columns([3, 2, 1])
        with col1:
            title = text_input(
                f"Paper {i + 1} title", value=old.get("title", ""), key=f"research_title_{i}",
            )
        with col2:
            venue = text_input(
                f"Paper {i + 1} venue or status", value=old.get("venue", ""),
                key=f"research_venue_{i}", placeholder="e.g. IEEE ICCCI / Under review",
            )
        with col3:
            year = text_input(
                f"Paper {i + 1} year", value=old.get("year", ""), key=f"research_year_{i}",
                max_chars=4, placeholder="2026",
            )
        summary = text_area(
            f"Paper {i + 1} summary", value=old.get("summary", ""), key=f"research_summary_{i}",
            height=80, placeholder="One or two sentences about what the paper shows.",
        )
        url = text_input(
            f"Paper {i + 1} link", value=old.get("url", ""), key=f"research_url_{i}",
            placeholder="https://doi.org/...",
        )
        paper = {
            "title": _clean(title),
            "venue": _clean(venue),
            "year": _clean(year),
            "summary": _clean(summary),
            "url": _clean(url),
        }
        if any(paper.values()):
            papers.append(paper)
    return papers
