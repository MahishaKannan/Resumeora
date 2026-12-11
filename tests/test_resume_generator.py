"""
Tests for services/resume_generator.py using a FAKE Gemini.

The fake returns answers we control, including answers that try to
change facts or invent achievements. No internet or API key is needed.
"""

import copy
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.resume_generator import (  # noqa: E402
    ResumeGenerationError,
    generate_resume,
)
from services.resume_schema import AIResumeContent  # noqa: E402
from tests.sample_data import make_profile  # noqa: E402


def fake_gemini(answer):
    """Create a fake AI function that always returns `answer`."""

    def ai_call(prompt, system_instruction, response_schema):
        ai_call.received = {
            "prompt": prompt,
            "system_instruction": system_instruction,
            "response_schema": response_schema,
        }
        return answer if isinstance(answer, str) else json.dumps(answer)

    return ai_call


GOOD_ANSWER = {
    "summary": "Python developer with experience building AI tools in Streamlit.",
    "projects": [
        {"index": 0, "bullets": ["Built an AI resume generator using Python and Streamlit."]},
        {"index": 1, "bullets": ["Developed an app that shows city weather forecasts."]},
    ],
    "experience": [
        {"index": 0, "bullets": ["Building an AI resume generator using Gemini."]},
    ],
}

# A "dishonest" AI answer that tries to change every kind of fact.
FACT_CHANGING_ANSWER = {
    "name": "Dr. Fake Person",
    "email": "fake@evil.com",
    "degree": "PhD in Artificial Intelligence",
    "college": "Harvard University",
    "cgpa": "10.0",
    "graduation_year": "2015",
    "technical_skills": ["Rust", "Kubernetes"],
    "summary": "Python developer focused on AI tools.",
    "projects": [
        {"index": 0, "name": "Google Search", "bullets": ["Built an AI resume generator."]},
        {"index": 1, "name": "Fake Project", "bullets": ["Shows weather forecasts."]},
    ],
    "experience": [
        {
            "index": 0,
            "role": "Chief Technology Officer",
            "company": "Google",
            "duration": "2010 - 2025",
            "bullets": ["Building an AI resume generator."],
        }
    ],
}


# ---------- Facts are always preserved ----------

def test_fake_gemini_cannot_change_facts():
    profile = make_profile()
    resume = generate_resume(profile, fake_gemini(FACT_CHANGING_ANSWER))

    assert resume["personal"] == profile["personal"]          # name, email, phone, links
    assert resume["education"] == profile["education"]        # degree, college, CGPA, year
    assert resume["skills"] == profile["skills"]
    assert resume["certifications"] == profile["certifications"]
    assert resume["target_role"] == "Python Developer"
    assert [p["name"] for p in resume["projects"]] == ["Resumeora", "Weather App"]

    job = resume["experience"][0]
    assert job["company"] == "Wyntrix Innovations"
    assert job["role"] == "Generative AI Intern"
    assert job["duration"] == "Dec 2026 - Feb 2027"

    # None of the fake facts appear anywhere in the final resume.
    everything = json.dumps(resume)
    for fake in ["Dr. Fake Person", "fake@evil.com", "PhD", "Harvard", "10.0",
                 "2015", "Google", "Chief Technology Officer", "2010", "Kubernetes"]:
        assert fake not in everything


def test_original_form_data_is_never_changed():
    profile = make_profile()
    original = copy.deepcopy(profile)
    resume = generate_resume(profile, fake_gemini(FACT_CHANGING_ANSWER))
    assert profile == original

    # Editing the resume must not affect the form data either.
    resume["personal"]["name"] = "Changed"
    resume["skills"]["technical"].append("Changed")
    assert profile == original


# ---------- Invented content is removed ----------

def test_invented_numbers_are_removed():
    answer = copy.deepcopy(GOOD_ANSWER)
    answer["projects"][0]["bullets"].append("Improved accuracy by 40% for 10,000 users.")
    resume = generate_resume(make_profile(), fake_gemini(answer))
    bullets = resume["projects"][0]["bullets"]
    assert not any("40%" in b for b in bullets)
    assert len(resume["removed_statements"]) == 1


def test_invented_tools_are_removed():
    answer = copy.deepcopy(GOOD_ANSWER)
    answer["experience"][0]["bullets"].append("Deployed the app on AWS with Docker.")
    resume = generate_resume(make_profile(), fake_gemini(answer))
    assert not any("AWS" in b for b in resume["experience"][0]["bullets"])
    assert "AWS" in resume["removed_statements"][0]


def test_invented_summary_sentence_is_removed():
    answer = copy.deepcopy(GOOD_ANSWER)
    answer["summary"] = "Python developer building AI tools. Led a team of 12 engineers."
    resume = generate_resume(make_profile(), fake_gemini(answer))
    assert resume["summary"] == "Python developer building AI tools."


def test_if_every_bullet_is_removed_the_users_own_words_are_used():
    answer = copy.deepcopy(GOOD_ANSWER)
    answer["projects"][0]["bullets"] = ["Increased revenue by 300%."]
    resume = generate_resume(make_profile(), fake_gemini(answer))
    assert resume["projects"][0]["bullets"] == [
        "AI resume generator built with Python and Streamlit."
    ]
    assert resume["projects"][0]["ai_written"] is False


# ---------- Invalid or incomplete answers ----------

def test_answer_that_is_not_json_raises_a_friendly_error():
    with pytest.raises(ResumeGenerationError):
        generate_resume(make_profile(), fake_gemini("Sorry, I cannot help with that."))


def test_answer_with_wrong_types_raises_a_friendly_error():
    with pytest.raises(ResumeGenerationError):
        generate_resume(make_profile(), fake_gemini({"summary": "Hi", "projects": "not a list"}))


def test_empty_answer_falls_back_to_the_users_own_words():
    resume = generate_resume(make_profile(), fake_gemini({}))
    assert resume["summary"] == "Aspiring Python developer interested in AI applications."
    assert resume["projects"][1]["bullets"] == ["Shows the weather forecast for a city."]
    assert resume["experience"][0]["bullets"] == ["Building an AI resume generator using Gemini."]


def test_unknown_indexes_are_ignored_and_bullets_are_limited():
    answer = copy.deepcopy(GOOD_ANSWER)
    answer["projects"].append({"index": 7, "bullets": ["Made-up project."]})
    answer["projects"][0]["bullets"] = [f"Built feature number {i}." for i in ["one", "two", "three", "four", "five"]]
    resume = generate_resume(make_profile(), fake_gemini(answer))
    assert len(resume["projects"]) == 2
    assert len(resume["projects"][0]["bullets"]) == 4


def test_gemini_receives_the_rules_and_schema():
    ai_call = fake_gemini(GOOD_ANSWER)
    generate_resume(make_profile(), ai_call)
    assert ai_call.received["response_schema"] is AIResumeContent
    assert "never invent" in ai_call.received["system_instruction"].lower()
    assert "Wyntrix Innovations" in ai_call.received["prompt"]
