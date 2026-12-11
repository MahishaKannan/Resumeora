"""
Automatic tests for utils/validators.py.

Run from the project folder with:
    pytest
"""

import os
import sys

# Let the tests import from the project folder.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.validators import (  # noqa: E402
    is_valid_cgpa,
    is_valid_email,
    is_valid_phone,
    is_valid_url,
    is_valid_year,
    validate_profile,
)


def make_profile(**changes) -> dict:
    """Build a complete, valid profile. Pass changes to break one part."""
    profile = {
        "personal": {
            "name": "Asha Kumar", "email": "asha@example.com", "phone": "+91 98765 43210",
            "location": "Chennai", "linkedin": "", "github": "",
        },
        "career": {"target_role": "Python Developer", "objective": ""},
        "education": {
            "degree": "B.Tech CSE", "college": "ABC College",
            "graduation_year": "2027", "cgpa": "8.5",
        },
        "skills": {"technical": ["Python"], "soft": []},
        "projects": [],
        "experience": [],
        "certifications": [],
    }
    for section, values in changes.items():
        if isinstance(values, dict):
            profile[section].update(values)  # change some fields in a section
        else:
            profile[section] = values  # replace a whole list (projects, etc.)
    return profile


def test_email():
    assert is_valid_email("name@example.com")
    assert not is_valid_email("name@")
    assert not is_valid_email("name example.com")


def test_phone():
    assert is_valid_phone("+91 98765 43210")
    assert not is_valid_phone("12ab")
    assert not is_valid_phone("123")


def test_links():
    assert is_valid_url("https://www.linkedin.com/in/asha", "linkedin.com")
    assert not is_valid_url("linkedin.com/in/asha", "linkedin.com")
    assert not is_valid_url("https://gitlab.com/asha", "github.com")


def test_cgpa_and_year():
    assert is_valid_cgpa("8.5")
    assert not is_valid_cgpa("11")
    assert not is_valid_cgpa("abc")
    assert is_valid_year("2027")
    assert not is_valid_year("20x7")


def test_valid_profile_has_no_errors():
    assert validate_profile(make_profile()) == []


def test_missing_required_fields():
    errors = validate_profile(make_profile(personal={"name": ""}, skills={"technical": []}))
    assert "Full name is required." in errors
    assert "Add at least one technical skill." in errors


def test_project_needs_name_and_description():
    errors = validate_profile(make_profile(projects=[{"name": "Chatbot", "description": ""}]))
    assert any("Project 1" in error for error in errors)


# ---------- Phase 3: one link rule for the whole app ----------
from utils.validators import link_problem, tab_for_error  # noqa: E402


def test_https_links_are_accepted_for_every_link_type():
    assert is_valid_url("https://github.com/asha", "github.com")
    assert is_valid_url("https://github.com/asha/resumeora", "github.com")
    assert is_valid_url("https://www.linkedin.com/in/asha", "linkedin.com")
    assert is_valid_url("https://in.linkedin.com/in/asha", "linkedin.com")
    assert is_valid_url("https://leetcode.com/u/asha", "leetcode.com")
    assert is_valid_url("https://asha.dev")                      # portfolio
    assert is_valid_url("https://resumeora.streamlit.app")       # live demo
    assert is_valid_url("https://coursera.org/verify/ABC123")    # certificate
    assert is_valid_url("https://doi.org/10.1000/xyz")           # research paper


def test_unsafe_and_insecure_links_are_rejected():
    for bad in ["http://github.com/asha", "javascript:alert(1)", "JavaScript:alert(1)",
                "data:text/html,hi", "file:///etc/passwd", "vbscript:msgbox", "ftp://x.com/a",
                "mailto:asha@example.com", "https://", "https://localhost", "github.com/asha",
                "https://git hub.com/asha", " https://asha .dev"]:
        assert not is_valid_url(bad), bad
    assert "not secure" in link_problem("http://asha.dev")


def test_domain_checks_cannot_be_tricked():
    assert not is_valid_url("https://evil.com/?github.com", "github.com")
    assert not is_valid_url("https://github.com.evil.com/asha", "github.com")
    assert not is_valid_url("https://notleetcode.com/u/asha", "leetcode.com")


def test_new_link_fields_are_checked_in_the_form():
    errors = validate_profile(make_profile(
        personal={"leetcode": "https://hackerrank.com/asha", "portfolio": "javascript:alert(1)"},
        projects=[{"name": "Bot", "description": "A bot.", "technologies": "",
                   "github_url": "https://gitlab.com/a/b", "demo_url": "http://bot.app"}],
        certifications=[{"name": "", "issuer": "Coursera", "date": "", "url": "data:x"}],
        research=[{"title": "", "venue": "", "year": "20x6", "summary": "", "url": "ftp://x.org"}],
    ))
    expected = ["LeetCode link", "Portfolio link must start with https://",
                "Project 1: GitHub link", "Project 1: live demo link must start with https:// (http:// is not secure)",
                "Certificate 1: add the certificate name", "Certificate 1: link must start with https://",
                "Research paper 1: add the paper title", "Research paper 1: enter a valid 4-digit year",
                "Research paper 1: link must start with https://"]
    for text in expected:
        assert any(text in error for error in errors), text


def test_project_with_only_a_link_still_needs_name_and_description():
    errors = validate_profile(make_profile(projects=[
        {"name": "", "description": "", "technologies": "", "github_url": "https://github.com/a/b", "demo_url": ""}
    ]))
    assert "Project 1: fill in both the name and the description." in errors


def test_old_certificate_text_still_passes():
    assert validate_profile(make_profile(certifications=["Python Basics - Coursera"])) == []


def test_errors_name_the_tab_to_fix():
    # Seven editor tabs since the client upgrade (client requirement 2).
    assert tab_for_error("Full name is required.") == "Personal & links"
    assert tab_for_error("LeetCode link should look like ...") == "Personal & links"
    assert tab_for_error("Target job role is required.") == "Career"
    assert tab_for_error("CGPA must be a number between 0 and 10.") == "Education"
    assert tab_for_error("Add at least one technical skill.") == "Skills"
    assert tab_for_error("Project 2: fill in both the name and the description.") == "Projects"
    assert tab_for_error("Experience 1: role and company are required.") == "Experience"
    assert tab_for_error("Certificate 1: add the certificate name.") == "Certificates & research"
    assert tab_for_error("Research paper 1: add the paper title.") == "Certificates & research"
