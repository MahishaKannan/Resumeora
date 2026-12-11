"""
Tests for Download / Upload My Data, format 3 (client upgrade).

Format 3 adds "extras": theme, one-page fit, saved profiles, job tracker,
calendar, versions, cover letter and target job. Old format 1 and 2 files
must still load. Unsafe or invalid extras are skipped with a note.
"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.calendar_service import new_event  # noqa: E402
from services.job_tracker import new_job  # noqa: E402
from services.versions import make_version  # noqa: E402
from utils.data_io import DataImportError, export_data, import_all, import_data  # noqa: E402
from utils.sample_profile import sample_profile  # noqa: E402


def extras():
    profile = sample_profile()
    return {"theme": "Ocean Blue", "one_page": True,
            "saved_profiles": {"Data roles": profile},
            "jobs": [new_job(company="Sample Corp", role="Data Analyst", status="Applied",
                             url="https://jobs.example.com/1")],
            "events": [new_event(title="Interview with Sample Corp", type="Interview", date="2026-12-20")],
            "versions": [make_version(profile, None, "Before applying")],
            "target_job": {"title": "Data Analyst", "company": "Sample Corp", "description": "Python and SQL"}}


def test_without_extras_the_file_stays_format_2():
    document = json.loads(export_data(sample_profile()))
    assert document["format_version"] == 2 and "extras" not in document


def test_extras_round_trip():
    raw = export_data(sample_profile(), "Executive Timeline", "Impressive", extras=extras())
    assert json.loads(raw)["format_version"] == 3
    profile, choices, loaded, notes = import_all(raw)
    assert profile["personal"]["name"] == "Riya Sharma"
    assert choices["resume_template"] == "Executive Timeline" and choices["resume_style"] == "Impressive"
    assert loaded["theme"] == "Ocean Blue" and loaded["one_page"] is True
    assert loaded["jobs"][0]["company"] == "Sample Corp"
    assert loaded["events"][0]["type"] == "Interview"
    assert loaded["versions"][0]["label"] == "Before applying"
    assert "Data roles" in loaded["saved_profiles"] and loaded["target_job"]["company"] == "Sample Corp"
    assert notes == [] or all(isinstance(n, str) for n in notes)


def test_import_data_still_returns_three_values_for_old_callers():
    profile, choices, notes = import_data(export_data(sample_profile(), extras=extras()))
    assert profile["career"]["target_role"] == "Data Analyst" and isinstance(notes, list)


def modified(change):
    document = json.loads(export_data(sample_profile(), extras=extras()))
    change(document["extras"])
    return json.dumps(document).encode()


def test_unknown_theme_is_ignored():
    _, _, loaded, _ = import_all(modified(lambda e: e.update(theme="Hot Pink")))
    assert "theme" not in loaded


def test_job_with_unsafe_link_is_skipped_with_a_note():
    def change(e):
        e["jobs"][0]["url"] = "javascript:alert(1)"
    _, _, loaded, notes = import_all(modified(change))
    assert "jobs" not in loaded and any("job" in n.lower() for n in notes)


def test_event_with_bad_date_is_skipped():
    def change(e):
        e["events"][0]["date"] = "next tuesday"
    _, _, loaded, notes = import_all(modified(change))
    assert "events" not in loaded and notes


def test_saved_profile_with_unsafe_link_is_skipped():
    def change(e):
        e["saved_profiles"]["Data roles"]["personal"]["github"] = "javascript:alert(1)"
    _, _, loaded, notes = import_all(modified(change))
    assert "saved_profiles" not in loaded and any("unsafe" in n for n in notes)


def test_unknown_extra_keys_are_dropped():
    _, _, loaded, _ = import_all(modified(lambda e: e.update(api_key="should-not-load", script="<script>")))
    assert "api_key" not in loaded and "script" not in loaded


def test_future_format_version_is_rejected():
    document = json.loads(export_data(sample_profile(), extras=extras()))
    document["format_version"] = 99
    with pytest.raises(DataImportError):
        import_all(json.dumps(document).encode())
