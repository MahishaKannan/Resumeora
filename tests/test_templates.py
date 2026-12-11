"""
Phase 5 tests: the four resume templates and the Templates page.
A fake Gemini is used. No internet, browser or API key is needed.
"""

import json
import os
import re
import sys

import pytest
from streamlit.testing.v1 import AppTest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import services.ai_service as ai_service  # noqa: E402
from components.resume_preview import resume_html  # noqa: E402
from services.resume_generator import generate_resume  # noqa: E402
from services.resume_templates import SAMPLE_RESUME, TEMPLATES, get_template_spec  # noqa: E402
from tests.sample_data import make_profile, make_profile_v2  # noqa: E402
from utils.profile_model import TEMPLATE_NAMES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_PATH = os.path.join(ROOT, "app.py")
CSS = open(os.path.join(ROOT, "assets", "css", "templates.css"), encoding="utf-8").read()

ANSWER = {"summary": "Python developer building AI tools.",
          "projects": [{"index": 0, "bullets": ["Built an AI resume generator with Python and Streamlit."]}],
          "experience": [{"index": 0, "bullets": ["Building an AI resume generator using Gemini."]}],
          "research": [{"index": 0, "summary": "Keeping facts while improving wording."}]}


def make_resume(style="Professional", profile=None):
    return generate_resume(profile or make_profile_v2(), lambda **kw: json.dumps(ANSWER), style)


FACTS = ["Asha Kumar", "Python Developer", "Final-year CSE student", "asha@example.com",
         "+91 98765 43210", "Chennai, India", "B.Tech Computer Science", "ABC College of Engineering",
         "2027", "CGPA 8.6", "Python", "Teamwork", "Resumeora", "Python, Streamlit, Gemini", "Weather App",
         "Generative AI Intern", "Wyntrix Innovations", "Dec 2026 - Feb 2027", "Python Basics",
         "Coursera", "Fact-safe resume generation", "Student AI Symposium",
         "Built an AI resume generator with Python and Streamlit."]
LINKS = ["mailto:asha@example.com", "https://www.linkedin.com/in/asha", "https://github.com/asha",
         "https://leetcode.com/u/asha", "https://asha.dev", "https://github.com/asha/resumeora",
         "https://resumeora.streamlit.app", "https://coursera.org/verify/ABC123", "https://doi.org/10.1000/xyz"]


def test_exactly_five_named_templates_with_their_own_design():
    # Client requirement 6: five genuinely different layouts (was four before the upgrade).
    assert list(TEMPLATES) == TEMPLATE_NAMES == ["Classic ATS", "Modern Professional",
                                                  "Minimal Elegant", "Creative Professional",
                                                  "Executive Timeline"]
    keys = [spec["key"] for spec in TEMPLATES.values()]
    assert len(set(keys)) == 5
    for key in keys:  # every template has real CSS rules, not just a name
        assert len(re.findall(rf"\.rv-{key}\b", CSS)) >= 5


@pytest.mark.parametrize("style", ["Professional", "Impressive"])
@pytest.mark.parametrize("template", TEMPLATE_NAMES)
def test_every_template_shows_every_fact_and_link_in_both_styles(template, style):
    html = resume_html(make_resume(style), template)
    assert f"rv-{TEMPLATES[template]['key']}" in html
    assert f"{style} style" in html and f"{template} template" in html
    for fact in FACTS:
        assert fact in html, f"{fact} missing in {template}"
    for link in LINKS:
        assert f'href="{link}"' in html, f"{link} not clickable in {template}"
    assert html.count("<a ") == html.count('target="_blank" rel="noopener noreferrer"')


def test_templates_produce_different_layouts():
    resume = make_resume()
    pages = {name: resume_html(resume, name) for name in TEMPLATE_NAMES}
    assert len(set(pages.values())) == 5
    assert 'class="rv-side"' in pages["Creative Professional"]
    assert 'class="rv-tl-item"' in pages["Executive Timeline"]
    assert 'class="rv-tl-item"' not in pages["Modern Professional"]
    assert 'class="rv-side"' not in pages["Classic ATS"]
    assert "rv-chip" in pages["Modern Professional"] and "rv-chip" not in pages["Classic ATS"]


def test_no_real_heading_tags_so_streamlit_adds_no_anchor_links():
    html = resume_html(make_resume(), "Modern Professional")
    assert not re.search(r"<h[1-6]", html)
    assert 'role="heading"' in html


def test_classic_ats_uses_only_black_white_and_grey():
    classic_rules = [line for line in CSS.splitlines() if "rv-classic" in line]
    colours = re.findall(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b", "\n".join(classic_rules))
    assert colours
    for colour in colours:
        if len(colour) == 3:
            colour = "".join(c * 2 for c in colour)
        r, g, b = colour[0:2], colour[2:4], colour[4:6]
        assert r == g == b, f"#{colour} is not grey"
    html = resume_html(make_resume(), "Classic ATS")
    assert "<table" not in html and "<img" not in html


def test_unknown_template_falls_back_to_classic_ats():
    spec = get_template_spec("Neon")
    assert {k: v for k, v in spec.items() if k != "theme"} == TEMPLATES["Classic ATS"]
    assert "rv-classic" in resume_html(make_resume(), "Neon")


def test_older_resume_without_new_fields_still_renders_in_every_template():
    resume = make_resume(profile=make_profile())
    for name in TEMPLATE_NAMES:
        html = resume_html(resume, name)
        assert "Python Basics - Coursera" in html and "Asha Kumar" in html


def test_unsafe_links_are_never_clickable():
    profile = make_profile_v2()
    profile["research"][0]["url"] = "javascript:alert(1)"
    profile["certifications"][0]["url"] = "http://coursera.org/x"
    for name in TEMPLATE_NAMES:
        html = resume_html(make_resume(profile=profile), name)
        assert "javascript:" not in html and "http://coursera" not in html


def test_responsive_rules_stack_two_column_layouts_on_phones():
    phone = CSS[CSS.index("@container (max-width: 620px)"):]
    assert ".resume-preview.rv-creative { display: block" in phone
    assert ".rv-minimal .rv-section { grid-template-columns: 1fr" in phone


def test_sample_resume_is_fictional_and_renders():
    assert SAMPLE_RESUME["personal"]["email"].endswith("@example.com")
    for name in TEMPLATE_NAMES:
        assert "Riya Sharma" in resume_html(SAMPLE_RESUME, name)


# ---------- In the app ----------

def open_page(page, profile=None, resume=None, template=None):
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.secrets["GEMINI_API_KEY"] = "test-key"
    if profile is not None:
        app.session_state["profile"] = profile
    if resume is not None:
        app.session_state["generated_resume"] = resume
    if template:
        app.session_state["resume_template"] = template
    app.run()
    app.radio(key="page").set_value(page).run()
    assert not app.exception, app.exception
    return app


def test_templates_page_shows_five_cards_and_selects_a_template():
    app = open_page("Templates")
    html = "".join(m.value for m in app.markdown)
    for name in TEMPLATE_NAMES:
        assert name in html
    assert html.count('class="rz-tpl-thumb"') == 5
    assert any("haven't saved your details" in i.value for i in app.info)
    app.button(key="use_modern").click().run()
    assert app.session_state["resume_template"] == "Modern Professional"
    assert app.button(key="use_modern").disabled
    assert not app.button(key="use_classic").disabled


def test_templates_page_shows_the_users_resume_in_the_selected_template():
    app = open_page("Templates", profile=make_profile_v2(), resume=make_resume("Impressive"),
                    template="Creative Professional")
    html = "".join(m.value for m in app.markdown)
    assert "Your resume in Creative Professional" in html
    assert html.count("Wyntrix Innovations") == 1  # the user's own resume (thumbnails use the sample)
    assert "rv-creative" in html


def test_templates_page_button_opens_build_resume():
    app = open_page("Templates")
    app.button(key="tpl_go_builder").click().run()
    assert app.radio(key="page").value == "Build Resume"


def test_build_resume_template_picker_changes_the_preview(monkeypatch):
    monkeypatch.setattr(ai_service, "generate_json", lambda **kw: json.dumps(ANSWER))
    app = open_page("Build Resume", profile=make_profile_v2())
    next(b for b in app.button if "Generate Resume" in b.label).click().run()
    for name in reversed(TEMPLATE_NAMES):  # end on Classic ATS, so every pick is a change
        app.radio(key="template_picker").set_value(name).run()
        assert app.session_state["resume_template"] == name
        html = "".join(m.value for m in app.markdown)
        assert f"rv-{TEMPLATES[name]['key']}" in html
    # the choice made on the Templates page shows up on Build Resume too
    app.radio(key="page").set_value("Templates").run()
    app.button(key="use_minimal").click().run()
    app.radio(key="page").set_value("Build Resume").run()
    assert app.radio(key="template_picker").value == "Minimal Elegant"
