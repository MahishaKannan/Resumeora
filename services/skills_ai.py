"""
Skill suggestions and skill-gap analysis.

Instant part (no AI): sorts the user's current skills into groups and
shows which ones are backed by a project or job ("shown in your work")
and which are only listed.
Gemini part: skills the target job usually needs, suggested new skills
(never ones the user already has), a learning roadmap and the kinds of
resources to use. No links are generated, because AI can invent web
addresses; resources are named in words only.

Existing skills and suggested skills are always shown separately.
"""

from pydantic import BaseModel, Field

from services.ai_service import AIServiceError
from services.ai_tasks import ask, profile_for_ai, trim
from services.keywords import contains, find_skills
from utils.profile_model import upgrade_profile

GROUPS = {
    "Programming languages": {"python", "java", "c", "c++", "javascript", "typescript", "kotlin", "swift", "go",
                              "rust", "php", "ruby", "r", "matlab", "sql", "html", "css", "bash"},
    "Frameworks and libraries": {"react", "node.js", "django", "flask", "streamlit", "angular", "vue", "next.js",
                                 "express", "spring", "spring boot", "fastapi", "flutter", "pandas", "numpy",
                                 "tensorflow", "pytorch", "keras", "scikit-learn", "opencv", "langchain"},
    "Data and AI": {"machine learning", "deep learning", "generative ai", "data analysis", "power bi", "excel",
                    "tableau", "statistics", "nlp", "computer vision", "llm", "prompt engineering",
                    "data visualization", "hugging face", "spark", "hadoop"},
    "Tools and platforms": {"git", "github", "aws", "docker", "kubernetes", "azure", "google cloud", "gcp",
                            "linux", "jira", "figma", "postman", "jenkins", "terraform", "firebase", "mysql",
                            "postgresql", "mongodb", "sqlite", "redis"},
}
PRIORITIES = ["High", "Medium", "Low"]


def analyse_current_skills(profile: dict) -> dict:
    """{"groups": {group: [skills]}, "shown": [...], "listed_only": [...], "soft": [...]}."""
    full, _ = upgrade_profile(profile)
    work_text = " ".join(f"{p['name']} {p['technologies']} {p['description']}" for p in full["projects"])
    work_text += " " + " ".join(e["description"] for e in full["experience"])
    groups = {name: [] for name in GROUPS}
    groups["Other technical skills"] = []
    for skill in full["skills"]["technical"]:
        group = next((g for g, members in GROUPS.items() if skill.lower() in members), "Other technical skills")
        groups[group].append(skill)
    shown = [s for s in full["skills"]["technical"] if contains(work_text, s)]
    return {"groups": {k: v for k, v in groups.items() if v}, "shown": shown,
            "listed_only": [s for s in full["skills"]["technical"] if s not in shown],
            "soft": full["skills"]["soft"]}


class SuggestedSkill(BaseModel):
    name: str
    reason: str = ""
    priority: str = "Medium"


class RoadmapStep(BaseModel):
    title: str
    skills: list[str] = Field(default_factory=list)
    activities: list[str] = Field(default_factory=list)
    weeks: int = 2


class SkillAdvice(BaseModel):
    job_skills: list[str] = Field(default_factory=list)
    suggested: list[SuggestedSkill] = Field(default_factory=list)
    roadmap: list[RoadmapStep] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)


SKILL_TASK = (
    "You are a careful career mentor. For the candidate's target role (and job description, if given): "
    "1) list up to 12 skills this role commonly needs in 'job_skills'; "
    "2) suggest up to 8 NEW skills the candidate does not already list, each with a one-sentence reason and a "
    "priority of High, Medium or Low; "
    "3) give a learning roadmap of 3 to 5 steps, each with a title, the skills covered, 2-3 practical "
    "activities (for example a small project to build) and an estimated number of weeks; "
    "4) name up to 6 kinds of learning resources in words (for example 'official Python documentation'). "
    "Do NOT include any web addresses or links. Do not claim the candidate has any skill they did not list."
)


def ai_skill_advice(profile: dict, job_description: str = "", ai_call=None) -> dict:
    full, _ = upgrade_profile(profile)
    mine = {s.lower() for s in full["skills"]["technical"] + full["skills"]["soft"]}
    data = {"candidate": profile_for_ai(profile), "target_job_description": trim(job_description)}
    answer = ask(data, SKILL_TASK, SkillAdvice, ai_call)

    def clean(text, limit=80):
        text = " ".join(str(text).split())[:limit]
        return "" if "http" in text.lower() or "www." in text.lower() else text

    job_skills = list(dict.fromkeys(s for s in (clean(x) for x in answer.job_skills + find_skills(job_description))
                                    if s))[:15]
    suggested, seen = [], set()
    for item in answer.suggested:
        name = clean(item.name)
        if not name or name.lower() in mine or name.lower() in seen:
            continue  # never "suggest" a skill the user already has
        seen.add(name.lower())
        suggested.append({"name": name, "reason": clean(item.reason, 240),
                          "priority": item.priority if item.priority in PRIORITIES else "Medium"})
    roadmap = [{"title": clean(step.title, 100), "skills": [clean(s) for s in step.skills if clean(s)][:6],
                "activities": [clean(a, 200) for a in step.activities if clean(a, 200)][:4],
                "weeks": max(1, min(12, int(step.weeks)))} for step in answer.roadmap[:6] if clean(step.title)]
    resources = [r for r in (clean(x, 120) for x in answer.resources) if r][:8]
    if not job_skills and not suggested and not roadmap:
        raise AIServiceError("Gemini returned an empty skill analysis. Please try again.")
    have = [s for s in job_skills if s.lower() in mine]
    missing = [s for s in job_skills if s.lower() not in mine]
    return {"job_skills": job_skills, "have": have, "missing": missing, "suggested": suggested,
            "roadmap": roadmap, "resources": resources}


def skills_report(current: dict, advice: dict | None, role: str = "") -> dict:
    sections = [{"heading": "Your current skills (from your profile)",
                 "bullets": [f"{g}: {', '.join(s)}" for g, s in current["groups"].items()]
                 + ([f"Soft skills: {', '.join(current['soft'])}"] if current["soft"] else [])},
                {"heading": "Shown in your projects or experience",
                 "paragraphs": [", ".join(current["shown"]) or "None yet. Mention your skills in your project "
                                                              "descriptions to back them up."]},
                {"heading": "Listed but not shown in your work",
                 "paragraphs": [", ".join(current["listed_only"]) or "None."]}]
    if advice:
        sections += [
            {"heading": "Skills the role usually needs (AI suggestion)",
             "table": [["Skill", "You have it?"]] + [[s, "Yes" if s in advice["have"] else "Gap"]
                                                     for s in advice["job_skills"]]},
            {"heading": "Suggested new skills (AI suggestion, not yours yet)",
             "table": [["Skill", "Priority", "Why"]] + [[s["name"], s["priority"], s["reason"]]
                                                       for s in advice["suggested"]]},
            {"heading": "Learning roadmap",
             "bullets": [f"Step {i}: {step['title']} ({step['weeks']} weeks) - skills: {', '.join(step['skills'])}"
                         f". Activities: {'; '.join(step['activities'])}"
                         for i, step in enumerate(advice["roadmap"], start=1)]},
            {"heading": "Recommended kinds of resources", "bullets": advice["resources"]},
        ]
    return {"title": "Skill Gap Report", "subtitle": f"Target role: {role}" if role else "",
            "note": "Suggested skills are recommendations to learn, not skills you already have.",
            "sections": sections}
