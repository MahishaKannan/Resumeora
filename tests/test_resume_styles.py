"""
Phase 4 tests: Professional and Impressive styles, fact protection in
both styles, same-entry achievement checks, no padding, whole-entry
fallback and the animated loader. A FAKE Gemini is used: no internet,
no API key.
"""

import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from components.resume_preview import resume_html  # noqa: E402
from components.ui import AI_STEPS, ai_loader  # noqa: E402
from services import fact_checker  # noqa: E402
from services.prompts import (  # noqa: E402
    STYLE_INSTRUCTIONS,
    SYSTEM_INSTRUCTION,
    build_resume_prompt,
    build_system_instruction,
)
from services.resume_generator import generate_resume  # noqa: E402
from tests.sample_data import make_profile, make_profile_v2  # noqa: E402

STYLES = ["Professional", "Impressive"]


def fake_gemini(answer):
    def ai_call(prompt, system_instruction, response_schema):
        ai_call.received = {"prompt": prompt, "system_instruction": system_instruction}
        return json.dumps(answer)
    return ai_call


GOOD = {
    "summary": "Python developer building AI tools with Streamlit.",
    "projects": [{"index": 0, "bullets": ["Engineered an AI resume generator in Python and Streamlit."]},
                 {"index": 1, "bullets": ["Developed an app that shows a city's weather forecast."]}],
    "experience": [{"index": 0, "bullets": ["Building an AI resume generator using Gemini."]}],
    "research": [{"index": 0, "summary": "Studies keeping facts while improving resume wording."}],
}

# A dishonest answer that tries to change every protected fact.
FACT_CHANGING = dict(copy.deepcopy(GOOD), **{
    "name": "Fake", "email": "fake@evil.com", "headline": "CEO", "linkedin": "https://evil.com",
    "degree": "PhD", "college": "Harvard", "cgpa": "10", "graduation_year": "2001",
    "technical_skills": ["Rust"],
})
FACT_CHANGING["projects"][0].update({"name": "Google Search", "technologies": "Rust",
                                     "github_url": "https://github.com/evil/x", "demo_url": "https://evil.com"})
FACT_CHANGING["experience"][0].update({"role": "CTO", "company": "Google", "duration": "2001"})
FACT_CHANGING["research"][0].update({"title": "Fake paper", "venue": "Nature", "year": "1999",
                                     "url": "https://evil.com/paper"})
FACT_CHANGING["certifications"] = [{"name": "Fake cert", "url": "https://evil.com/cert"}]


# ---------- Style instructions ----------

def test_each_style_sends_its_own_instructions_with_the_honesty_rules():
    for style in STYLES:
        call = fake_gemini(GOOD)
        generate_resume(make_profile_v2(), call, style)
        text = call.received["system_instruction"]
        assert text.startswith(SYSTEM_INSTRUCTION)
        assert STYLE_INSTRUCTIONS[style] in text
        assert f'"writing_style": "{style}"' in call.received["prompt"]
    assert STYLE_INSTRUCTIONS["Professional"] != STYLE_INSTRUCTIONS["Impressive"]


def test_unknown_style_falls_back_to_professional():
    assert build_system_instruction("Shiny") == build_system_instruction("Professional")
    resume = generate_resume(make_profile_v2(), fake_gemini(GOOD), "Shiny")
    assert resume["style"] == "Professional"


def test_impressive_forbids_inferred_benefits_and_claims():
    text = STYLE_INSTRUCTIONS["Impressive"].lower()
    for word in ["never add benefits", "outcomes", "results", "responsibilities", "claims",
                 "same project, job or paper", "honesty rules above always win"]:
        assert word in text


def test_bullet_rule_says_up_to_four_with_no_minimum():
    rules = SYSTEM_INSTRUCTION.lower()
    assert "up to 4 bullets" in rules and "never add a bullet just to reach a number" in rules
    assert "2 to 4 bullets" not in rules


def test_request_contains_new_fields_but_no_links():
    prompt = build_resume_prompt(make_profile_v2(), "Impressive")
    for text in ["Final-year CSE student", "Python, Streamlit, Gemini", "Coursera",
                 "Fact-safe resume generation", "Student AI Symposium", "Keeping facts"]:
        assert text in prompt
    assert "https://" not in prompt


# ---------- Fact protection in both styles ----------

@pytest.mark.parametrize("style", STYLES)
def test_fake_gemini_cannot_change_any_protected_fact(style):
    profile = make_profile_v2()
    original = copy.deepcopy(profile)
    resume = generate_resume(profile, fake_gemini(FACT_CHANGING), style)
    assert profile == original                       # the form is never changed
    assert resume["personal"] == profile["personal"]  # name, contacts, headline, every profile link
    assert resume["education"] == profile["education"]
    assert resume["skills"] == profile["skills"]
    for got, want in zip(resume["projects"], profile["projects"]):
        assert (got["name"], got["technologies"], got["github_url"], got["demo_url"]) == \
               (want["name"], want["technologies"], want["github_url"], want["demo_url"])
    job, want = resume["experience"][0], profile["experience"][0]
    assert (job["role"], job["company"], job["duration"]) == (want["role"], want["company"], want["duration"])
    paper, want = resume["research"][0], profile["research"][0]
    assert (paper["title"], paper["venue"], paper["year"], paper["url"]) == \
           (want["title"], want["venue"], want["year"], want["url"])
    assert resume["certification_details"] == profile["certifications"]
    everything = json.dumps(resume)
    for fake in ["fake@evil.com", "evil.com", "Harvard", "PhD", "Google", "CTO", "Rust",
                 "Nature", "1999", "2001", "Fake paper", "Fake cert"]:
        assert fake not in everything
    assert resume["style"] == style


@pytest.mark.parametrize("style", STYLES)
def test_invented_numbers_tools_and_claims_make_the_entry_fall_back(style):
    for bad in ["Served 5,000 users.", "Deployed on AWS.", "Award-winning resume generator."]:
        answer = copy.deepcopy(GOOD)
        answer["projects"][0]["bullets"].append(bad)
        resume = generate_resume(make_profile_v2(), fake_gemini(answer), style)
        assert resume["projects"][0]["bullets"] == ["AI resume generator built with Python and Streamlit."]
        assert resume["projects"][0]["ai_written"] is False
        assert resume["removed_statements"]
        # the other project is untouched
        assert resume["projects"][1]["bullets"] == ["Developed an app that shows a city's weather forecast."]


@pytest.mark.parametrize("style", STYLES)
def test_claim_word_is_kept_when_written_in_the_same_entry(style):
    profile = make_profile_v2()
    profile["projects"][0]["description"] = "AI resume generator that won first place at a hackathon."
    answer = copy.deepcopy(GOOD)
    answer["projects"][0]["bullets"] = ["Engineered an AI resume generator that won first place at a hackathon."]
    resume = generate_resume(profile, fake_gemini(answer), style)
    assert resume["projects"][0]["bullets"] == answer["projects"][0]["bullets"]
    assert resume["projects"][0]["ai_written"] is True


def test_claim_in_one_entry_does_not_justify_a_claim_in_another():
    profile = make_profile_v2()
    profile["projects"][0]["description"] = "AI resume generator that won first place at a hackathon."
    answer = copy.deepcopy(GOOD)
    answer["projects"][1]["bullets"] = ["Built an award-winning weather app."]
    answer["experience"][0]["bullets"] = ["Won first place while building a resume generator."]
    answer["summary"] = "Award-winning Python developer. Builds AI tools with Streamlit."
    resume = generate_resume(profile, fake_gemini(answer))
    assert resume["projects"][1]["bullets"] == ["Shows the weather forecast for a city."]
    assert resume["experience"][0]["bullets"] == ["Building an AI resume generator using Gemini."]
    assert resume["summary"] == "Builds AI tools with Streamlit."


def test_entry_checks_use_only_that_entrys_text():
    assert fact_checker.find_unsupported_claims("An award-winning app", "built a weather app") == \
        ["award", "award-winning"]
    assert fact_checker.find_unsupported_claims("Won first place", "this app won first place") == []
    # numbers and tools are still checked against everything the user typed (unchanged)
    assert fact_checker.check_sentence("Built with Python", "python", "weather app") == []


# ---------- No padding, at most four ----------

def test_one_bullet_stays_one_and_six_become_four():
    answer = copy.deepcopy(GOOD)
    answer["projects"][1]["bullets"] = [f"Shows the forecast, part {w}." for w in
                                        ["one", "two", "three", "four", "five", "six"]]
    resume = generate_resume(make_profile_v2(), fake_gemini(answer))
    assert len(resume["projects"][0]["bullets"]) == 1
    assert len(resume["projects"][1]["bullets"]) == 4


def test_entry_without_description_gets_no_bullets():
    profile = make_profile_v2()
    profile["experience"][0]["description"] = ""
    answer = copy.deepcopy(GOOD)
    answer["experience"][0]["bullets"] = ["Built many things."]
    resume = generate_resume(profile, fake_gemini(answer))
    assert resume["experience"][0]["bullets"] == []


# ---------- Fallbacks ----------

def test_summary_with_no_surviving_sentence_uses_the_career_objective():
    answer = dict(GOOD, summary="Ranked first in 2025. Holds a patent.")
    resume = generate_resume(make_profile_v2(), fake_gemini(answer), "Impressive")
    assert resume["summary"] == "Aspiring Python developer interested in AI applications."


def test_research_summary_kept_replaced_or_missing():
    resume = generate_resume(make_profile_v2(), fake_gemini(GOOD))
    assert resume["research"][0]["summary"] == GOOD["research"][0]["summary"]
    bad = dict(GOOD, research=[{"index": 0, "summary": "Won an award at 3 conferences."}])
    resume = generate_resume(make_profile_v2(), fake_gemini(bad))
    assert resume["research"][0]["summary"] == "Keeping facts while improving wording."
    resume = generate_resume(make_profile_v2(), fake_gemini(dict(GOOD, research=[])))
    assert resume["research"][0]["summary"] == "Keeping facts while improving wording."


def test_older_saved_data_still_generates_in_both_styles():
    for style in STYLES:
        profile = make_profile()
        resume = generate_resume(profile, fake_gemini(GOOD), style)
        assert resume["certifications"] == ["Python Basics - Coursera"]
        assert resume["research"] == [] and profile == make_profile()


# ---------- Preview and loader ----------

def test_preview_shows_new_sections_badge_and_only_safe_links():
    profile = make_profile_v2()
    profile["projects"][1]["demo_url"] = "javascript:alert(1)"
    html = resume_html(generate_resume(profile, fake_gemini(GOOD), "Impressive"))
    for text in ["Impressive style", "Final-year CSE student", "Python, Streamlit, Gemini",
                 "View certificate", "Read paper", "Student AI Symposium", "leetcode.com/u/asha",
                 "https://github.com/asha/resumeora", "https://asha.dev", "mailto:asha@example.com"]:
        assert text in html
    assert "javascript:" not in html
    assert html.count('rel="noopener noreferrer"') == html.count("<a ")


def test_preview_escapes_html_from_the_ai():
    answer = dict(GOOD, summary="<script>alert()</script> Python developer.")
    html = resume_html(generate_resume(make_profile_v2(), fake_gemini(answer)))
    assert "<script>" not in html and "&lt;script&gt;" in html


def test_loader_names_the_style_and_shows_the_steps():
    html = ai_loader("Impressive")
    assert "Writing in the Impressive style" in html and 'role="status"' in html
    for step in AI_STEPS:
        assert step in html
    assert "%" not in html.replace("style=", "")  # the bar never claims a percentage
