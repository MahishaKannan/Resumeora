"""Tests for services/prompts.py (what we send to Gemini)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.prompts import SYSTEM_INSTRUCTION, build_resume_prompt  # noqa: E402
from tests.sample_data import make_profile  # noqa: E402


def test_prompt_contains_the_users_details():
    prompt = build_resume_prompt(make_profile())
    for text in ["Python Developer", "B.Tech Computer Science", "Resumeora",
                 "Wyntrix Innovations", "Generative AI Intern", "Streamlit"]:
        assert text in prompt


def test_prompt_numbers_projects_and_jobs_with_an_index():
    prompt = build_resume_prompt(make_profile())
    assert '"index": 0' in prompt and '"index": 1' in prompt


def test_rules_forbid_inventing_content():
    rules = SYSTEM_INSTRUCTION.lower()
    for word in ["never invent", "numbers", "percentages", "responsibilities",
                 "tools", "skills", "qualifications", "experience"]:
        assert word in rules
