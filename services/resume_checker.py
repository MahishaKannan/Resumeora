"""
Resume Checker (instant, no AI): grades every bullet point A to F.

Each bullet gets two scores out of 50:
- Clarity: a sensible length, no weak filler phrases, no "I / my".
- Impact: starts with a strong action verb, names a tool or skill, and
  shows a result or a number.
Grade = clarity + impact: A 85+, B 70+, C 55+, D 40+, otherwise F.

The checker only gives advice. It never invents numbers: when a bullet has
no result, it suggests adding one ONLY if the user really has it.
"""

import re

from services.keywords import find_skills

ACTION_VERBS = {
    "Built and created": ["Built", "Created", "Developed", "Designed", "Implemented", "Engineered",
                          "Launched", "Prototyped", "Programmed", "Automated", "Deployed", "Integrated"],
    "Improved": ["Improved", "Optimised", "Optimized", "Reduced", "Increased", "Streamlined", "Enhanced",
                 "Refactored", "Accelerated", "Simplified", "Upgraded", "Strengthened"],
    "Led and organised": ["Led", "Managed", "Coordinated", "Organised", "Organized", "Mentored", "Directed",
                          "Planned", "Supervised", "Facilitated", "Spearheaded", "Initiated"],
    "Analysed": ["Analysed", "Analyzed", "Evaluated", "Researched", "Investigated", "Measured", "Tested",
                 "Assessed", "Modelled", "Modeled", "Forecasted", "Identified", "Validated"],
    "Communicated": ["Presented", "Documented", "Wrote", "Explained", "Trained", "Collaborated",
                     "Negotiated", "Reported", "Published", "Demonstrated", "Authored"],
    "Supported": ["Supported", "Resolved", "Maintained", "Assisted", "Prepared", "Configured",
                  "Monitored", "Cleaned", "Migrated", "Reviewed", "Debugged", "Fixed"],
}
ALL_VERBS = {verb.lower() for verbs in ACTION_VERBS.values() for verb in verbs}

WEAK_PHRASES = ["responsible for", "worked on", "helped with", "helped to", "duties included", "involved in",
                "tasked with", "various", "etc", "and so on", "many things", "stuff", "hard-working",
                "team player", "in charge of", "participated in", "assisted with"]
FIRST_PERSON = re.compile(r"\b(i|me|my|mine|we|our)\b", re.IGNORECASE)
RESULT_WORDS = re.compile(r"\d|%|\b(reduced|increased|improved|saved|faster|fewer|grew|cut|doubled|"
                          r"users|customers|accuracy|time|cost)\b", re.IGNORECASE)
MIN_WORDS, MAX_WORDS = 8, 30


def _grade(score: int) -> str:
    return "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D" if score >= 40 else "F"


def first_word(text: str) -> str:
    match = re.match(r"[^A-Za-z]*([A-Za-z]+)", text or "")
    return match.group(1) if match else ""


def grade_bullet(text: str) -> dict:
    text = (text or "").strip()
    words = len(text.split())
    issues, tips = [], []

    clarity = 50
    if words < MIN_WORDS:
        clarity -= 20
        issues.append("Too short to show what you did.")
        tips.append("Say what you built or did, with which tool, and why it mattered.")
    elif words > MAX_WORDS:
        clarity -= 15
        issues.append(f"Long ({words} words). Recruiters skim.")
        tips.append("Split it into two bullets or remove filler words.")
    weak = [p for p in WEAK_PHRASES if re.search(rf"\b{re.escape(p)}\b", text, re.IGNORECASE)]
    if weak:
        clarity -= 15
        issues.append("Weak phrase: " + ", ".join(f'"{w}"' for w in weak) + ".")
        tips.append("Replace it with a direct action verb from the verb bank.")
    if FIRST_PERSON.search(text):
        clarity -= 10
        issues.append('Uses "I/my/we". Resumes usually leave these out.')
        tips.append('Start with the verb instead, e.g. "Built..." rather than "I built...".')

    impact = 0
    verb = first_word(text)
    if verb.lower() in ALL_VERBS or (verb.lower().endswith("ed") and len(verb) > 4):
        impact += 20
    else:
        issues.append("Doesn't start with an action verb.")
        tips.append("Start with a strong verb such as Built, Analysed, Led or Improved.")
    if find_skills(text):
        impact += 15
    else:
        tips.append("Name the tool or skill you used, if it is relevant.")
    if RESULT_WORDS.search(text):
        impact += 15
    else:
        issues.append("No result or outcome shown.")
        tips.append("Add the result or a number ONLY if it is true (for example how many users or "
                    "how much time it saved). Never invent one.")

    clarity = max(0, clarity)
    score = clarity + impact
    return {"text": text, "score": score, "grade": _grade(score), "clarity": clarity, "impact": impact,
            "issues": issues, "tips": list(dict.fromkeys(tips)), "weak": score < 55}


def bullets_from_resume(resume: dict) -> list[dict]:
    """Every bullet with where it comes from: [{"where", "text"}]."""
    items = []
    for project in resume.get("projects", []):
        items += [{"where": f"Project: {project.get('name', '')}", "text": b} for b in project.get("bullets", [])]
    for job in resume.get("experience", []):
        items += [{"where": f"Experience: {job.get('role', '')}", "text": b} for b in job.get("bullets", [])]
    return items


def check_resume(resume: dict) -> dict:
    graded = [{**item, **grade_bullet(item["text"])} for item in bullets_from_resume(resume)]
    average = round(sum(g["score"] for g in graded) / len(graded)) if graded else 0
    return {"bullets": graded, "average": average, "grade": _grade(average) if graded else "-",
            "weak": [g for g in graded if g["weak"]]}


def checker_report(result: dict) -> dict:
    return {
        "title": "Resume Bullet Check",
        "note": "Grades are rule-based estimates of clarity and impact. Only add numbers that are true.",
        "sections": [
            {"heading": f"Overall: {result['grade']} ({result['average']}/100)",
             "paragraphs": [f"{len(result['bullets'])} bullets checked, {len(result['weak'])} need work."]},
            {"heading": "Every bullet",
             "table": [["Grade", "Where", "Bullet", "Advice"]] + [
                 [g["grade"], g["where"], g["text"], " ".join(g["tips"][:2]) or "Good bullet."]
                 for g in result["bullets"]]},
            {"heading": "Action verb bank", "bullets": [f"{k}: {', '.join(v)}" for k, v in ACTION_VERBS.items()]},
        ],
    }
