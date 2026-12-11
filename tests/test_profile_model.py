"""
Tests for utils/profile_model.py: the saved data format and the
automatic upgrade of older saved data (Phase 3).
"""

import copy

from tests.sample_data import make_profile, make_profile_v2
from utils.profile_model import (
    CERTIFICATION_FIELDS,
    PERSONAL_FIELDS,
    PROJECT_FIELDS,
    RESEARCH_FIELDS,
    certification_label,
    empty_profile,
    upgrade_profile,
)

OLD_PERSONAL = ["name", "email", "phone", "location", "linkedin", "github"]


def old_saved_data() -> dict:
    """Data exactly as the app saved it before Phase 3, with http:// links."""
    data = make_profile()
    data["personal"]["linkedin"] = "http://www.linkedin.com/in/asha"
    data["personal"]["github"] = "http://github.com/asha"
    data["certifications"] = ["Python Basics - Coursera", "SQL 101"]
    return data


def test_old_data_keeps_every_value_it_had():
    old = old_saved_data()
    new, _ = upgrade_profile(old)
    for field in OLD_PERSONAL:
        if field not in ("linkedin", "github"):
            assert new["personal"][field] == old["personal"][field]
    assert new["career"] == old["career"]
    assert new["education"] == old["education"]
    assert new["skills"] == old["skills"]
    for old_project, new_project in zip(old["projects"], new["projects"]):
        assert new_project["name"] == old_project["name"]
        assert new_project["description"] == old_project["description"]
    for old_job, new_job in zip(old["experience"], new["experience"]):
        for key in ["role", "company", "duration", "description"]:
            assert new_job[key] == old_job[key]


def test_old_data_gains_every_new_field_empty():
    new, _ = upgrade_profile(old_saved_data())
    assert set(new["personal"]) == set(PERSONAL_FIELDS)
    assert new["personal"]["headline"] == new["personal"]["leetcode"] == new["personal"]["portfolio"] == ""
    for project in new["projects"]:
        assert set(project) == set(PROJECT_FIELDS)
        assert project["technologies"] == project["github_url"] == project["demo_url"] == ""
    assert new["research"] == []


def test_plain_text_certificates_become_entries_without_loss():
    new, notes = upgrade_profile(old_saved_data())
    assert new["certifications"] == [
        {"name": "Python Basics - Coursera", "issuer": "", "date": "", "url": ""},
        {"name": "SQL 101", "issuer": "", "date": "", "url": ""},
    ]
    assert any("plain text" in note for note in notes)


def test_http_links_are_upgraded_to_https():
    new, notes = upgrade_profile(old_saved_data())
    assert new["personal"]["linkedin"] == "https://www.linkedin.com/in/asha"
    assert new["personal"]["github"] == "https://github.com/asha"
    assert sum("http:// to https://" in note for note in notes) == 2


def test_new_format_passes_through_unchanged():
    data = make_profile_v2()
    new, notes = upgrade_profile(data)
    assert new == data
    assert notes == []
    again, _ = upgrade_profile(new)
    assert again == new


def test_upgrade_never_changes_the_input():
    old = old_saved_data()
    before = copy.deepcopy(old)
    upgrade_profile(old)
    assert old == before


def test_unknown_keys_are_dropped():
    data = make_profile_v2()
    data["GEMINI_API_KEY"] = "secret-key"
    data["personal"]["api_key"] = "secret-key"
    new, _ = upgrade_profile(data)
    assert "secret-key" not in str(new)


def test_empty_or_broken_input_gives_an_empty_profile():
    assert upgrade_profile({})[0] == empty_profile()
    assert upgrade_profile(None)[0] == empty_profile()
    broken = {"personal": "oops", "projects": "oops", "skills": {"technical": "Python"}}
    assert upgrade_profile(broken)[0] == empty_profile()


def test_numbers_saved_as_numbers_become_text():
    data = make_profile()
    data["education"]["graduation_year"] = 2027
    data["education"]["cgpa"] = 8.6
    new, _ = upgrade_profile(data)
    assert new["education"]["graduation_year"] == "2027"
    assert new["education"]["cgpa"] == "8.6"


def test_entry_fields_are_complete():
    new, _ = upgrade_profile(make_profile_v2())
    assert set(new["certifications"][0]) == set(CERTIFICATION_FIELDS)
    assert set(new["research"][0]) == set(RESEARCH_FIELDS)


def test_certification_label_handles_both_formats():
    assert certification_label("SQL 101") == "SQL 101"
    assert certification_label({"name": "Python Basics", "issuer": "Coursera", "date": "2025", "url": ""}) \
        == "Python Basics - Coursera (2025)"
    assert certification_label({"name": "AWS", "issuer": "", "date": "", "url": ""}) == "AWS"
