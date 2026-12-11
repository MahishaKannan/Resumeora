"""
Keyword tools shared by Job Match, the ATS review and AI resume targeting.

Everything here is plain Python (no AI), so it is instant, free and gives
the same answer every time. It finds:
- skills, using a dictionary of common skills and tools;
- other important words in a job description (words used more than once);
- which of those keywords appear in the user's resume or profile.

Scores are estimates: they count words, they don't understand meaning.
"""

import re
from collections import Counter
from html import escape

from utils.skills import EXTRA_KNOWN_TOOLS, SOFT_SKILL_OPTIONS, TECHNICAL_SKILL_OPTIONS

EXTRA_SKILLS = [
    "Data Visualization", "Statistics", "Data Cleaning", "ETL", "Agile", "Scrum", "CI/CD",
    "Unit Testing", "Testing", "NLP", "Natural Language Processing", "Computer Vision", "LLM",
    "Prompt Engineering", "Cloud", "Microservices", "API", "Object-Oriented Programming", "OOP",
    "Data Structures", "Algorithms", "DSA", "Big Data", "Data Mining", "A/B Testing", "Looker",
    "Google Sheets", "Analytics", "Dashboards", "Reporting", "Customer Service", "Negotiation",
    "Project Management", "Stakeholder Management", "Research", "Writing", "SEO", "Marketing",
    "UI Design", "UX Design", "Accessibility", "Networking", "Cybersecurity", "DevOps", "Bash",
]

SKILL_DICTIONARY = list(dict.fromkeys(TECHNICAL_SKILL_OPTIONS + EXTRA_KNOWN_TOOLS + EXTRA_SKILLS
                                      + SOFT_SKILL_OPTIONS))
SOFT_SKILLS = set(SOFT_SKILL_OPTIONS) | {"Customer Service", "Negotiation", "Stakeholder Management", "Writing"}

STOPWORDS = set("""a about above after again all also am an and any are as at be been being below between both
but by can could did do does doing down during each few for from further had has have having he her here hers
him his how i if in into is it its itself just me more most my no nor not now of off on once only or other our
ours out over own same she should so some such than that the their them then there these they this those
through to too under until up very was we were what when where which while who whom why will with would you
your yours role team work working job candidate candidates company looking join us apply experience years
year strong good great ability skills skill knowledge understanding including include required requirements
preferred responsibilities using use must plus etc within across new will well able across per day based
opportunity position environment ensure related relevant across help""".split())


def _pattern(skill: str) -> re.Pattern:
    """Whole-word match that also works for names like C++, Node.js and CI/CD."""
    flags = 0 if len(skill) <= 2 else re.IGNORECASE  # short names (C, R, Go) must match exactly
    return re.compile(rf"(?<![\w+#.]){re.escape(skill)}(?![\w+#])", flags)


_PATTERNS = {skill: _pattern(skill) for skill in SKILL_DICTIONARY}


def find_skills(text: str) -> list[str]:
    """Known skills mentioned in `text`, in dictionary order, without duplicates."""
    text = text or ""
    return [skill for skill, pattern in _PATTERNS.items() if pattern.search(text)]


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{2,}", (text or "").lower())
            if w.strip(".-") not in STOPWORDS]


def extract_keywords(job_description: str, limit: int = 25) -> list[str]:
    """Skills from the dictionary first, then other words the job description repeats."""
    skills = find_skills(job_description)
    covered = {s.lower() for s in skills}
    counts = Counter(w.strip(".-") for w in _words(job_description))
    others = [w for w, n in counts.most_common() if n >= 2 and w not in covered and len(w) > 3]
    return (skills + others)[:limit]


def contains(text: str, keyword: str) -> bool:
    if keyword in _PATTERNS:
        return bool(_PATTERNS[keyword].search(text or ""))
    return bool(re.search(rf"(?<![\w]){re.escape(keyword)}(?![\w])", text or "", re.IGNORECASE))


def partly_contains(text: str, keyword: str) -> bool:
    """A related form of the word, e.g. 'analysis' for 'analytics' (same first 5 letters)."""
    if len(keyword) < 6 or " " in keyword or keyword in _PATTERNS:
        return False  # skill names must match exactly (Tableau is not "tables")
    stem = keyword.lower()[:5]
    return any(word.startswith(stem) for word in re.findall(r"[a-z]+", (text or "").lower()))


def keyword_match(text: str, keywords: list[str]) -> dict:
    """{"matched", "partial", "missing", "score"}; score is 0-100 (partial counts half)."""
    matched, partial, missing = [], [], []
    for keyword in keywords:
        if contains(text, keyword):
            matched.append(keyword)
        elif partly_contains(text, keyword):
            partial.append(keyword)
        else:
            missing.append(keyword)
    score = round(100 * (len(matched) + 0.5 * len(partial)) / len(keywords)) if keywords else 0
    return {"matched": matched, "partial": partial, "missing": missing, "score": score}


def highlight_html(text: str, matched: list[str], partial: list[str] = ()) -> str:
    """Escape `text` and wrap matched keywords in green and partial ones in amber."""
    safe = escape(text or "")
    for keyword in sorted(matched, key=len, reverse=True):
        safe = re.sub(rf"(?<![\w>+#])({re.escape(escape(keyword))})(?![\w<+#])",
                      r'<mark class="rz-kw-hit">\1</mark>', safe, flags=re.IGNORECASE)
    for keyword in partial:
        safe = re.sub(rf"(?<![\w>])({re.escape(keyword[:5])}[a-z]*)(?![\w<])",
                      r'<mark class="rz-kw-part">\1</mark>', safe, flags=re.IGNORECASE)
    return safe.replace("\n", "<br>")


def chips_html(words: list[str], css: str) -> str:
    return "".join(f'<span class="rz-kw {css}">{escape(w)}</span>' for w in words)


def profile_text(profile: dict) -> str:
    """Every word of the saved profile as one string (for matching)."""
    parts = []

    def add(value):
        if isinstance(value, dict):
            for item in value.values():
                add(item)
        elif isinstance(value, list):
            for item in value:
                add(item)
        elif isinstance(value, str):
            parts.append(value)

    add(profile)
    return "\n".join(parts)


def resume_text(resume: dict) -> str:
    """Every word shown on a resume (generated or draft) as one string."""
    return profile_text({k: v for k, v in resume.items() if k not in ("removed_statements", "style")})
