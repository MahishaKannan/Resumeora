"""Tests for services/fact_checker.py (finding invented numbers and tools)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.fact_checker import (  # noqa: E402
    check_sentence,
    find_unsupported_numbers,
    find_unsupported_tools,
    split_sentences,
)

USER_TEXT = "built a chatbot with python and streamlit for 50 users in 2026. cgpa 8.6"


def test_numbers_the_user_wrote_are_allowed():
    assert find_unsupported_numbers("Served 50 users in 2026", USER_TEXT) == []


def test_invented_numbers_and_percentages_are_found():
    assert find_unsupported_numbers("Improved speed by 40% for 1,000 users", USER_TEXT) == ["40%", "1,000"]


def test_tools_the_user_wrote_are_allowed():
    assert find_unsupported_tools("Built with Python and Streamlit", USER_TEXT) == []


def test_invented_tools_are_found():
    assert find_unsupported_tools("Deployed on AWS using Docker", USER_TEXT) == ["AWS", "Docker"]


def test_java_is_not_confused_with_javascript():
    assert find_unsupported_tools("Used JavaScript", "i know javascript") == []


def test_check_sentence_gives_reasons():
    reasons = check_sentence("Cut costs by 30% using TensorFlow", USER_TEXT)
    assert len(reasons) == 2


def test_split_sentences():
    assert split_sentences("One. Two! Three?") == ["One.", "Two!", "Three?"]
