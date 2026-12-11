"""
Tests for the Phase 3 Build Resume form, run in the real app with AppTest.

They prove that every existing field and key still works, that the new
fields are saved, that older saved data loads into the form, that errors
name the tab to fix, and that a fake Gemini still generates a resume
from the new format. No browser, internet or API key is needed.
"""

import copy
import json
import os

from streamlit.testing.v1 import AppTest

import services.ai_service as ai_service
from tests.sample_data import make_profile, make_profile_v2

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")

# Every widget key the form had before Phase 3, except "certifications"
# (that one text box became separate certificate entries, as approved).
EXISTING_WIDGET_KEYS = [
    "name", "email", "phone", "location", "linkedin", "github", "target_role", "objective",
    "degree", "college", "graduation_year", "cgpa", "technical_skills", "soft_skills",
    "project_name_0", "project_description_0", "exp_role_0", "exp_company_0",
    "exp_duration_0", "exp_description_0",
]
EXISTING_APP_KEYS = ["page", "project_count", "experience_count"]


def open_builder(profile=None, secrets=None) -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    for key, value in (secrets or {}).items():
        app.secrets[key] = value
    if profile is not None:
        app.session_state["profile"] = profile
    app.run()
    app.radio(key="page").set_value("Build Resume").run()
    assert not app.exception, app.exception
    return app


def widget_keys(app: AppTest) -> set:
    keys = set()
    for kind in ["text_input", "text_area", "multiselect", "number_input"]:
        keys |= {w.key for w in getattr(app, kind)}
    return keys


def save(app: AppTest) -> AppTest:
    next(b for b in app.button if b.label == "💾 Save My Details").click().run()
    assert not app.exception, app.exception
    return app


def fill_valid_form(app: AppTest) -> AppTest:
    app.number_input(key="project_count").set_value(2).run()
    app.number_input(key="research_count").set_value(1).run()
    values = {
        "name": "Asha Kumar", "headline": "Final-year CSE student", "email": "asha@example.com",
        "phone": "+91 98765 43210", "location": "Chennai", "linkedin": "https://www.linkedin.com/in/asha",
        "github": "https://github.com/asha", "leetcode": "https://leetcode.com/u/asha",
        "portfolio": "https://asha.dev", "target_role": "Python Developer", "degree": "B.Tech CSE",
        "college": "ABC College", "graduation_year": "2027", "cgpa": "8.6",
        "project_name_0": "Resumeora", "project_tech_0": "Python, Streamlit",
        "project_github_0": "https://github.com/asha/resumeora",
        "project_demo_0": "https://resumeora.streamlit.app", "project_name_1": "Weather App",
        "exp_role_0": "GenAI Intern", "exp_company_0": "Wyntrix", "exp_duration_0": "Dec 2026",
        "cert_name_0": "Python Basics", "cert_issuer_0": "Coursera", "cert_date_0": "2025",
        "cert_url_0": "https://coursera.org/verify/ABC", "research_title_0": "Fact-safe resumes",
        "research_venue_0": "Student Symposium", "research_year_0": "2026",
        "research_url_0": "https://doi.org/10.1000/xyz",
    }
    for key, value in values.items():
        app.text_input(key=key).input(value)
    app.text_area(key="project_description_0").input("AI resume generator.")
    app.text_area(key="project_description_1").input("Shows forecasts.")
    app.text_area(key="research_summary_0").input("Keeping facts while improving wording.")
    app.multiselect(key="technical_skills").select("Python").select("Streamlit")
    app.multiselect(key="soft_skills").select("Teamwork")
    return app


def test_every_existing_field_and_key_is_still_on_the_form():
    app = open_builder()
    keys = widget_keys(app)
    for key in EXISTING_WIDGET_KEYS + ["project_count", "experience_count"]:
        assert key in keys, f"missing widget key: {key}"
    for key in ["headline", "leetcode", "portfolio", "project_tech_0", "project_github_0",
                "project_demo_0", "cert_name_0", "cert_issuer_0", "cert_date_0", "cert_url_0",
                "certification_count", "research_count"]:
        assert key in keys, f"missing new widget key: {key}"
    # Client upgrade: seven editor tabs (was five), after the three toolbar tabs.
    labels = [t.label for t in app.tabs]
    assert labels[-7:] == ["👤 Personal & links", "🎯 Career", "🎓 Education", "🛠️ Skills", "💡 Projects",
                           "💼 Experience", "🏅 Certificates & research"]


def test_valid_form_saves_old_and_new_fields():
    app = save(fill_valid_form(open_builder()))
    assert not app.error, app.error[0].value
    profile = app.session_state["profile"]
    assert profile["personal"]["name"] == "Asha Kumar"
    assert profile["personal"]["leetcode"] == "https://leetcode.com/u/asha"
    assert profile["personal"]["portfolio"] == "https://asha.dev"
    assert profile["skills"]["technical"] == ["Python", "Streamlit"]
    assert len(profile["projects"]) == 2
    assert profile["projects"][0]["github_url"] == "https://github.com/asha/resumeora"
    assert profile["experience"][0]["company"] == "Wyntrix"
    assert profile["certifications"] == [{"name": "Python Basics", "issuer": "Coursera",
                                          "date": "2025", "url": "https://coursera.org/verify/ABC"}]
    assert profile["research"][0]["title"] == "Fact-safe resumes"
    assert "saved" in app.success[0].value
    for key in EXISTING_APP_KEYS:
        assert key in app.session_state


def test_saved_details_show_link_cards_and_download_button():
    app = save(fill_valid_form(open_builder()))
    page = " ".join(m.value for m in app.markdown)
    for href in ['href="https://github.com/asha"', 'href="https://www.linkedin.com/in/asha"',
                 'href="https://leetcode.com/u/asha"', 'href="https://asha.dev"',
                 'href="mailto:asha@example.com"']:
        assert href in page, href
    assert page.count('rel="noopener noreferrer"') >= 5
    assert app.get("download_button"), "Download My Data button is missing"


def test_old_saved_data_loads_into_the_new_form():
    old = make_profile()
    old["personal"]["github"] = "http://github.com/asha"
    old["certifications"] = ["Python Basics - Coursera", "SQL 101"]
    app = open_builder(profile=copy.deepcopy(old))
    assert app.text_input(key="name").value == "Asha Kumar"
    assert app.text_input(key="github").value == "https://github.com/asha"   # upgraded
    assert app.text_input(key="headline").value == ""                        # new, empty
    assert app.number_input(key="certification_count").value == 2
    assert app.text_input(key="cert_name_0").value == "Python Basics - Coursera"
    assert app.text_input(key="cert_name_1").value == "SQL 101"
    assert app.text_input(key="project_name_1").value == "Weather App"
    app = save(app)
    assert not app.error
    saved = app.session_state["profile"]
    assert saved["personal"]["github"] == "https://github.com/asha"
    assert saved["education"] == old["education"]
    assert [c["name"] for c in saved["certifications"]] == ["Python Basics - Coursera", "SQL 101"]


def test_errors_name_the_tab_and_nothing_is_saved():
    app = open_builder()
    app.text_input(key="leetcode").input("https://hackerrank.com/asha")
    app.text_input(key="project_name_0").input("Bot")
    app.text_input(key="project_demo_0").input("javascript:alert(1)")
    app = save(app)
    message = app.error[0].value
    assert "Personal & links tab" in message and "Projects tab" in message and "Education tab" in message
    assert "Skills tab" in message and "Career tab" in message
    assert "LeetCode link" in message and "live demo link must start with https://" in message
    assert "profile" not in app.session_state


def test_fake_gemini_still_generates_from_the_new_format(monkeypatch):
    answer = {"summary": "Python developer building AI tools.",
              "projects": [{"index": 0, "bullets": ["Built an AI resume generator with Python and Streamlit."]}],
              "experience": [{"index": 0, "bullets": ["Building an AI resume generator using Gemini."]}]}
    monkeypatch.setattr(ai_service, "generate_json", lambda **kwargs: json.dumps(answer))
    profile = make_profile_v2()
    app = open_builder(profile=copy.deepcopy(profile), secrets={"GEMINI_API_KEY": "test-key"})
    next(b for b in app.button if "Generate Resume" in b.label).click().run()
    assert not app.exception, app.exception
    resume = app.session_state["generated_resume"]
    assert resume["personal"]["name"] == "Asha Kumar"
    assert resume["certifications"] == ["Python Basics - Coursera (2025)"]
    assert app.session_state["profile"] == profile    # the form data is never changed


def test_style_picker_generates_impressive_and_shows_badge_and_note(monkeypatch):
    answer = {"summary": "Python developer building AI tools.",
              "projects": [{"index": 0, "bullets": ["Engineered an AI resume generator."]}]}
    monkeypatch.setattr(ai_service, "generate_json", lambda **kwargs: json.dumps(answer))
    app = open_builder(profile=make_profile_v2(), secrets={"GEMINI_API_KEY": "test-key"})
    app.radio(key="style_picker").set_value("Impressive").run()
    assert app.session_state["resume_style"] == "Impressive"
    next(b for b in app.button if "Generate Resume" in b.label).click().run()
    assert not app.exception and not app.error
    assert app.session_state["generated_resume"]["style"] == "Impressive"
    assert any("Impressive style" in m.value for m in app.markdown)
    assert any("Regenerate" in b.label for b in app.button)
    app.radio(key="style_picker").set_value("Professional").run()
    assert any("You changed the style" in i.value for i in app.info)


def test_gemini_error_shows_friendly_message_and_button_works_again(monkeypatch):
    def broken(**kwargs):
        raise ai_service.AIServiceError("Gemini is busy right now. Please try again.")
    monkeypatch.setattr(ai_service, "generate_json", broken)
    app = open_builder(profile=make_profile_v2(), secrets={"GEMINI_API_KEY": "test-key"})
    next(b for b in app.button if "Generate Resume" in b.label).click().run()
    assert "Gemini is busy" in app.error[0].value
    assert "generated_resume" not in app.session_state
    assert not next(b for b in app.button if "Generate Resume" in b.label).disabled
