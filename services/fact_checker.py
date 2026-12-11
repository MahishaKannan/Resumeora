"""
Automatic checks that catch invented content in Gemini's writing.

The prompt already tells Gemini not to invent anything, but AI can still
make mistakes. These checks look at every sentence Gemini wrote and
flag it if it contains:
- a number or percentage that does not appear in the user's input,
- a known tool or technology that the user never mentioned, or
- an achievement word (like "award", "patent" or "revenue") that is not
  in the SAME entry the sentence belongs to (Phase 4). For example, a
  bullet for Project B is only checked against Project B's own name,
  technologies and description, so "won first place" written in
  Project A can't justify "award-winning" in Project B.

What happens to a flagged sentence is decided in resume_generator.py.

LIMITATION: this is a safety net, not a guarantee of complete factual
accuracy. Code cannot fully judge meaning, so a reworded sentence that
subtly changes what the user did, or a vague invented duty without
numbers, tool names or achievement words, can still slip through.
That is why the user must review the preview before using it.
"""

import re

from utils.skills import KNOWN_TOOLS

# Matches numbers like 5, 8.6, 1,000 and 40%.
NUMBER_PATTERN = re.compile(r"\d+(?:[.,]\d+)*%?")


def collect_user_text(profile: dict) -> str:
    """Join every piece of text the user typed into one lowercase string."""
    parts = []

    def add(value):
        if isinstance(value, dict):
            for item in value.values():
                add(item)
        elif isinstance(value, list):
            for item in value:
                add(item)
        elif value:
            parts.append(str(value))

    add(profile)
    return " ".join(parts).lower()


def _normalise_number(number: str) -> str:
    """Make '1,000' and '1000' compare as equal, and drop a trailing %."""
    return number.replace(",", "").rstrip("%")


def find_unsupported_numbers(text: str, user_text: str) -> list[str]:
    """Return numbers in `text` that the user never wrote."""
    user_numbers = {_normalise_number(n) for n in NUMBER_PATTERN.findall(user_text)}
    return [
        number for number in NUMBER_PATTERN.findall(text)
        if _normalise_number(number) not in user_numbers
    ]


def _mentions(text: str, tool: str) -> bool:
    """Return True if `tool` appears in `text` as a whole word (case ignored)."""
    pattern = r"(?<![\w])" + re.escape(tool.lower()) + r"(?![\w])"
    return re.search(pattern, text.lower()) is not None


def find_unsupported_tools(text: str, user_text: str) -> list[str]:
    """Return known tools mentioned in `text` that the user never mentioned."""
    return [
        tool for tool in KNOWN_TOOLS
        if _mentions(text, tool) and not _mentions(user_text, tool)
    ]


# Words that state an achievement. Allowed only if the user wrote them too.
CLAIM_WORDS = [
    "award", "awards", "award-winning", "winner", "won", "first place", "ranked",
    "patent", "patented", "revenue", "profit", "profits", "million", "millions",
    "thousand", "thousands", "hundreds", "promoted", "led a team", "managed a team",
    "record-breaking", "industry-leading", "world-class",
]


def find_unsupported_claims(text: str, scope_text: str) -> list[str]:
    """Return achievement words in `text` that are not in `scope_text`.

    Pass the text of the ONE entry the sentence belongs to (for example
    one project's name, technologies and description), not the whole resume.
    """
    return [
        word for word in CLAIM_WORDS
        if _mentions(text, word) and not _mentions(scope_text, word)
    ]


def entry_text(*parts) -> str:
    """Join the text of one entry (one project, job, paper...) into one lowercase string."""
    return collect_user_text(list(parts))


def check_sentence(sentence: str, user_text: str, claim_text: str | None = None) -> list[str]:
    """Return the reasons a sentence is unsupported (empty list = it is fine).

    Numbers and tools are checked against everything the user typed
    (`user_text`). Achievement words are checked against `claim_text`,
    the text of the same entry only. Without `claim_text`, `user_text`
    is used (this keeps older callers working).
    """
    if claim_text is None:
        claim_text = user_text
    reasons = []
    numbers = find_unsupported_numbers(sentence, user_text)
    if numbers:
        reasons.append("numbers not in your input: " + ", ".join(numbers))
    tools = find_unsupported_tools(sentence, user_text)
    if tools:
        reasons.append("tools not in your input: " + ", ".join(tools))
    claims = find_unsupported_claims(sentence, claim_text)
    if claims:
        reasons.append("achievement words not in this entry: " + ", ".join(claims))
    return reasons


def split_sentences(text: str) -> list[str]:
    """Split a paragraph into sentences."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
