"""
Tests for Download My Data and Upload My Data (utils/data_io.py).

A good file must come back exactly the same. A damaged, wrong, too big
or unsafe file must be rejected with a friendly message, and the API
key must never be written into the file.
"""

import json
import os

import pytest

from tests.sample_data import make_profile, make_profile_v2
from utils.data_io import MAX_FILE_BYTES, DataImportError, export_data, import_data

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def exported(profile=None, **changes) -> dict:
    document = json.loads(export_data(profile or make_profile_v2(), "Minimal Elegant", "Impressive"))
    document.update(changes)
    return document


def as_bytes(document) -> bytes:
    return json.dumps(document).encode("utf-8")


def test_download_then_upload_gives_back_exactly_the_same_data():
    original = make_profile_v2()
    profile, choices, notes = import_data(export_data(original, "Minimal Elegant", "Impressive"))
    assert profile == original
    assert choices == {"resume_template": "Minimal Elegant", "resume_style": "Impressive"}
    assert notes == []


def test_file_is_readable_json_with_app_name_and_version():
    document = json.loads(export_data(make_profile_v2()))
    assert document["app"] == "Resumeora"
    assert document["format_version"] == 2
    assert set(document) == {"app", "format_version", "saved_at", "profile", "choices"}


def test_api_key_is_never_in_the_file():
    profile = make_profile_v2()
    profile["GEMINI_API_KEY"] = "AIza-test-secret"          # even if it somehow got in
    profile["personal"]["gemini_api_key"] = "AIza-test-secret"
    text = export_data(profile).decode("utf-8")
    assert "AIza-test-secret" not in text
    assert "GEMINI_API_KEY" not in text
    # data_io never reads Streamlit secrets at all
    source = open(os.path.join(ROOT, "utils", "data_io.py"), encoding="utf-8").read()
    assert "st.secrets" not in source and "secrets.toml" not in source.replace("# ", "")


def test_old_format_profile_in_a_file_is_upgraded():
    old = make_profile()
    old["personal"]["github"] = "http://github.com/asha"
    document = {"app": "Resumeora", "format_version": 1, "profile": old}
    profile, choices, notes = import_data(as_bytes(document))
    assert profile["personal"]["github"] == "https://github.com/asha"
    assert profile["certifications"][0]["name"] == "Python Basics - Coursera"
    assert choices == {"resume_template": "Classic ATS", "resume_style": "Professional"}
    assert notes


@pytest.mark.parametrize("raw, message", [
    (b"", "damaged"),
    (b"{not json", "damaged"),
    (b"\xff\xfe\x00garbage", "damaged"),
    (b"[1, 2, 3]", "not made by Resumeora"),
    (b'{"app": "OtherApp", "profile": {}}', "not made by Resumeora"),
    (b'{"app": "Resumeora"}', "not made by Resumeora"),
    (b'{"app": "Resumeora", "format_version": 99, "profile": {}}', "newer or unknown version"),
])
def test_damaged_or_wrong_files_are_rejected(raw, message):
    with pytest.raises(DataImportError, match=message):
        import_data(raw)


def test_too_big_file_is_rejected():
    with pytest.raises(DataImportError, match="larger than 1 MB"):
        import_data(b" " * (MAX_FILE_BYTES + 1))


def test_too_long_field_and_too_many_entries_are_rejected():
    document = exported()
    document["profile"]["career"]["objective"] = "x" * 6000
    with pytest.raises(DataImportError, match="too long"):
        import_data(as_bytes(document))
    document = exported()
    document["profile"]["projects"] = document["profile"]["projects"] * 5
    with pytest.raises(DataImportError, match="more than 8 projects"):
        import_data(as_bytes(document))


@pytest.mark.parametrize("place, bad_link", [
    ("portfolio", "javascript:alert(1)"),
    ("leetcode", "data:text/html,hi"),
    ("project", "javascript:alert(1)"),
    ("certificate", "file:///etc/passwd"),
    ("research", "vbscript:msgbox"),
])
def test_unsafe_links_in_a_file_are_rejected(place, bad_link):
    document = exported()
    profile = document["profile"]
    if place in ("portfolio", "leetcode"):
        profile["personal"][place] = bad_link
    elif place == "project":
        profile["projects"][0]["demo_url"] = bad_link
    elif place == "certificate":
        profile["certifications"][0]["url"] = bad_link
    else:
        profile["research"][0]["url"] = bad_link
    with pytest.raises(DataImportError, match="not allowed"):
        import_data(as_bytes(document))


def test_file_that_fails_the_form_checks_is_rejected():
    document = exported()
    document["profile"]["personal"]["email"] = "not-an-email"
    with pytest.raises(DataImportError, match="valid email"):
        import_data(as_bytes(document))


def test_unknown_template_or_style_falls_back_to_defaults():
    document = exported(choices={"resume_template": "<script>", "resume_style": 7})
    _, choices, _ = import_data(as_bytes(document))
    assert choices == {"resume_template": "Classic ATS", "resume_style": "Professional"}
