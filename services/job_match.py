"""
Job Match (instant, no AI): compare the user's profile with a job description.

1. The job description is split into REQUIRED and NICE-TO-HAVE parts using
   cue words ("preferred", "nice to have", "bonus", "a plus"...).
2. Skills are found in each part with the skill dictionary.
3. Match % = 70% weight on required skills + 30% on nice-to-have skills.
   It is an ESTIMATE based on words, not a hiring decision.
"""

import re

from services.keywords import contains, find_skills, profile_text

NICE_CUES = ("nice to have", "nice-to-have", "preferred", "bonus", "a plus", "is a plus", "good to have",
             "desirable", "optional", "would be great", "advantage", "familiarity with")
REQUIRED_CUES = ("required", "requirements", "must have", "must-have", "you have", "you will need",
                 "qualifications", "responsibilities", "what you'll do", "we need")
REQUIRED_WEIGHT, NICE_WEIGHT = 0.7, 0.3


def split_requirements(job_description: str) -> tuple[str, str]:
    """Return (required text, nice-to-have text).

    A heading line containing a nice-to-have cue switches to nice-to-have
    until a required heading appears; other lines are judged one by one.
    """
    required, nice = [], []
    mode = "required"
    for line in (job_description or "").splitlines():
        lower = line.lower().strip()
        if not lower:
            continue
        is_heading = len(lower) < 60 and (lower.endswith(":") or not re.search(r"[.,;]", lower))
        if any(cue in lower for cue in NICE_CUES):
            if is_heading:
                mode = "nice"
                continue
            nice.append(line)
            continue
        if is_heading and any(cue in lower for cue in REQUIRED_CUES):
            mode = "required"
            continue
        (nice if mode == "nice" else required).append(line)
    return "\n".join(required), "\n".join(nice)


def analyse_match(profile: dict, job_description: str) -> dict:
    required_text, nice_text = split_requirements(job_description)
    required = find_skills(required_text)
    nice = [s for s in find_skills(nice_text) if s not in required]
    mine = profile_text(profile)
    have_required = [s for s in required if contains(mine, s)]
    have_nice = [s for s in nice if contains(mine, s)]
    missing_required = [s for s in required if s not in have_required]
    missing_nice = [s for s in nice if s not in have_nice]

    if not required and not nice:
        score = 0
    else:
        req_part = len(have_required) / len(required) if required else 1.0
        nice_part = len(have_nice) / len(nice) if nice else req_part
        score = round(100 * (REQUIRED_WEIGHT * req_part + NICE_WEIGHT * nice_part))

    level = ("Strong match" if score >= 75 else "Good match" if score >= 55
             else "Partial match" if score >= 35 else "Low match")
    explanation = []
    if required:
        explanation.append(f"You show {len(have_required)} of {len(required)} required skills "
                           f"({', '.join(have_required) or 'none yet'}).")
    else:
        explanation.append("No required skills from our skill list were found in this job description.")
    if nice:
        explanation.append(f"You show {len(have_nice)} of {len(nice)} nice-to-have skills.")
    explanation.append(f"Required skills count for {int(REQUIRED_WEIGHT * 100)}% of the estimate and "
                       f"nice-to-have skills for {int(NICE_WEIGHT * 100)}%.")

    recommendations = []
    if missing_required:
        recommendations.append("If you already have experience with " + ", ".join(missing_required[:6])
                               + ", add it to your skills and describe where you used it.")
        recommendations.append("If you don't, consider learning " + missing_required[0]
                               + " first: it is listed as required. See the Skills page for a roadmap.")
    if missing_nice:
        recommendations.append("Nice-to-have skills you could mention if true: " + ", ".join(missing_nice[:6]) + ".")
    if have_required:
        recommendations.append("Make sure your projects or experience show how you used "
                               + ", ".join(have_required[:4]) + ".")
    if not recommendations:
        recommendations.append("Paste a fuller job description with a skills list for a more useful estimate.")

    return {"required": required, "nice": nice, "have_required": have_required, "have_nice": have_nice,
            "missing_required": missing_required, "missing_nice": missing_nice, "score": score,
            "level": level, "explanation": explanation, "recommendations": recommendations}


def match_report(result: dict, job_title: str = "") -> dict:
    """The analysis as a report for PDF / Word / TXT download."""
    return {
        "title": "Job Match Report",
        "subtitle": f"Job: {job_title}" if job_title else "",
        "note": "The match percentage is an estimate based on skill keywords, not a hiring decision.",
        "sections": [
            {"heading": f"Estimated match: {result['score']}% ({result['level']})",
             "paragraphs": result["explanation"]},
            {"heading": "Required skills",
             "table": [["Skill", "In your profile?"]] + [[s, "Yes" if s in result["have_required"] else "Missing"]
                                                         for s in result["required"]]},
            {"heading": "Nice-to-have skills",
             "table": [["Skill", "In your profile?"]] + [[s, "Yes" if s in result["have_nice"] else "Missing"]
                                                         for s in result["nice"]]},
            {"heading": "Recommendations", "bullets": result["recommendations"]},
        ],
    }
