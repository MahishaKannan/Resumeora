"""
End-to-end tests of the new pages with Streamlit's AppTest (no browser).

They use the fictional sample profile and no API key, so they also prove the
app stays usable without Gemini.

These tests must behave the same on every computer, including one where the
developer has a real key in .env or .streamlit/secrets.toml. So the
`no_gemini_key` fixture hides BOTH places for the duration of each test (the
real files are never changed, and the key is never printed).
"""

import os
import sys

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


# Any non-empty value makes AppTest replace st.secrets for the run, so a real
# .streamlit/secrets.toml on the developer's computer is not used by these tests.
NO_SECRETS = {"_tests_run_without_a_gemini_key": True}


@pytest.fixture(autouse=True)
def no_gemini_key(monkeypatch):
    # Import ai_service first: on import it loads the project's .env into the
    # environment. Removing the variables AFTER that keeps a real .env from
    # putting the key back during the test.
    import services.ai_service  # noqa: F401
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)


def open_page(page: str) -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.secrets = dict(NO_SECRETS)
    app.run()
    app.radio(key="page").set_value(page).run()
    assert not app.exception
    return app


def with_sample_saved() -> AppTest:
    app = open_page("Build Resume")
    app.button(key="load_sample").click().run()
    app.button(key="save_details").click().run()
    assert not app.exception
    assert app.session_state["profile"]["personal"]["name"] == "Riya Sharma"
    return app


def test_sample_profile_saves_and_draft_is_offered_without_a_key():
    app = with_sample_saved()
    texts = " ".join(i.value for i in app.info)
    assert ".env" in texts and "draft" in texts


def test_dashboard_shows_progress_after_saving():
    app = with_sample_saved()
    app.radio(key="page").set_value("Dashboard").run()
    assert not app.exception
    page_text = " ".join(m.value for m in app.markdown)
    assert "Details saved" in page_text
    assert len(app.get("progress")) >= 5  # one completion bar per section


def test_job_tracker_adds_a_job():
    app = open_page("Job Tracker")
    app.button(key="jt_add").click().run()
    app.text_input(key="jt_company").set_value("Sample Corp")
    app.text_input(key="jt_role").set_value("Data Analyst")
    app.button(key="jt_save").click().run()
    assert not app.exception
    jobs = app.session_state["rz_jobs"]
    assert len(jobs) == 1 and jobs[0]["company"] == "Sample Corp" and jobs[0]["status"] == "Wishlist"


def test_job_tracker_rejects_a_job_without_company():
    app = open_page("Job Tracker")
    app.button(key="jt_add").click().run()
    app.text_input(key="jt_role").set_value("Data Analyst")
    app.button(key="jt_save").click().run()
    assert not app.exception
    assert "rz_jobs" not in app.session_state or not app.session_state["rz_jobs"]
    assert any("Company" in e.value for e in app.error)


def test_version_history_saves_a_snapshot():
    app = with_sample_saved()
    app.radio(key="page").set_value("Version History").run()
    app.text_input(key="vh_label").set_value("Before Sample Corp")
    app.button(key="vh_save").click().run()
    assert not app.exception
    assert app.session_state["rz_versions"][0]["label"] == "Before Sample Corp"


def test_job_match_scores_a_description():
    app = with_sample_saved()
    app.radio(key="page").set_value("Job Match").run()
    app.text_area(key="jm_description").set_value(
        "We are hiring a data analyst to build weekly reports.\nRequirements:\n- Python and SQL\n"
        "- Tableau dashboards\nNice to have:\n- AWS")
    app.button(key="jm_run").click().run()
    assert not app.exception
    result = app.session_state["jm_result"]
    assert "Python" in result["have_required"] and "Tableau" in result["missing_required"]
    assert "AWS" in result["missing_nice"] and 0 <= result["score"] <= 100


def test_ai_pages_explain_missing_key_instead_of_failing():
    app = with_sample_saved()
    for page in ("Skills", "ATS Review", "Interview Coach", "Career Messages"):
        app.radio(key="page").set_value(page).run()
        assert not app.exception, page
        shown = " ".join(x.value for x in list(app.info) + list(app.warning))
        assert "GEMINI_API_KEY" in shown or ".env" in shown, page
