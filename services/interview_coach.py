"""
Interview Coach.

Gemini writes practice questions from the user's resume and the target
job (technical, behavioural, project and role questions). The user
answers one at a time and gets STAR feedback: Situation, Task, Action
and Result, each scored 0-10, with strengths, improvements and an
improved sample answer.

The improved answer may only use facts from the user's profile or their
own answer: any sentence with an unsupported number, tool or achievement
is removed by the fact checker.

Without Gemini, quick_star_check() gives an instant, rule-based check of
whether each STAR part seems to be present.
"""

import re

from pydantic import BaseModel, Field

from services import fact_checker
from services.ai_service import AIServiceError
from services.ai_tasks import ask, check_paragraph, profile_for_ai, trim

QUESTION_TYPES = ["Technical", "Behavioural", "Project", "Role-specific"]
STAR_PARTS = ["situation", "task", "action", "result"]
MAX_ANSWER = 3000


class Question(BaseModel):
    type: str = "Behavioural"
    question: str
    tip: str = ""


class QuestionSet(BaseModel):
    questions: list[Question] = Field(default_factory=list)


class StarFeedback(BaseModel):
    situation: int = 0
    task: int = 0
    action: int = 0
    result: int = 0
    summary: str = ""
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    improved_answer: str = ""


QUESTION_TASK = (
    "You are an interview coach. Write {count} interview questions for this candidate and target job: a mix "
    "of Technical, Behavioural, Project (about the candidate's own projects or experience) and Role-specific "
    "questions. Each has a 'type' (one of Technical, Behavioural, Project, Role-specific), the 'question' and "
    "a one-sentence 'tip' on what a good answer covers. Only refer to projects and experience that are in the "
    "data."
)
FEEDBACK_TASK = (
    "You are an interview coach. Evaluate the candidate's answer to the question using the STAR method. "
    "Score situation, task, action and result from 0 to 10 each. Give a one-sentence summary, up to 3 "
    "strengths and up to 3 improvements. Then write an improved sample answer (120-200 words) in first person "
    "that uses ONLY facts from the candidate's profile or their own answer. If a result is missing, write "
    "'[add your real result here]' instead of inventing one."
)


def generate_questions(profile: dict, job_description: str = "", count: int = 8, ai_call=None) -> list[dict]:
    count = max(3, min(12, int(count)))
    data = {"candidate": profile_for_ai(profile), "target_job_description": trim(job_description)}
    answer = ask(data, QUESTION_TASK.format(count=count), QuestionSet, ai_call)
    questions, seen = [], set()
    for item in answer.questions:
        text = " ".join(item.question.split())
        if len(text) < 10 or text.lower() in seen:
            continue
        seen.add(text.lower())
        kind = next((t for t in QUESTION_TYPES if t.lower()[:6] in item.type.lower()), "Behavioural")
        questions.append({"type": kind, "question": text[:400], "tip": " ".join(item.tip.split())[:300]})
    if not questions:
        raise AIServiceError("Gemini returned no usable questions. Please try again.")
    return questions[:count]


def evaluate_answer(profile: dict, question: str, user_answer: str, ai_call=None) -> dict:
    user_answer = (user_answer or "").strip()[:MAX_ANSWER]
    if len(user_answer.split()) < 5:
        raise ValueError("Please write an answer of at least a few sentences first.")
    data = {"candidate": profile_for_ai(profile), "question": question, "candidate_answer": user_answer}
    answer = ask(data, FEEDBACK_TASK, StarFeedback, ai_call)
    scores = {part: max(0, min(10, int(getattr(answer, part)))) for part in STAR_PARTS}
    allowed = fact_checker.collect_user_text(profile) + " " + user_answer.lower()
    improved, removed = check_paragraph(answer.improved_answer, allowed)
    return {"scores": scores, "total": sum(scores.values()) * 100 // 40,
            "summary": answer.summary.strip()[:400],
            "strengths": [s.strip() for s in answer.strengths[:3] if s.strip()],
            "improvements": [s.strip() for s in answer.improvements[:3] if s.strip()],
            "improved_answer": improved, "removed": removed}


STAR_CUES = {
    "situation": r"\b(when|during|while|at my|in my|in our|project|internship|semester|team was|there was)\b",
    "task": r"\b(my (role|task|job|goal|responsibility)|i (needed|had) to|was asked|aim was|goal was|to make sure)\b",
    "action": r"\b(i (built|created|wrote|designed|led|used|analysed|analyzed|tested|fixed|organised|organized|"
              r"talked|decided|planned|learned|implemented|developed))\b",
    "result": r"\b(as a result|result|outcome|so that|which (led|helped|meant)|finally|in the end|improved|"
              r"reduced|increased|saved|learned that|feedback)\b|\d",
}


def quick_star_check(user_answer: str) -> dict:
    """Instant, rule-based check (no AI): which STAR parts seem present."""
    text = (user_answer or "").lower()
    found = {part: bool(re.search(pattern, text)) for part, pattern in STAR_CUES.items()}
    tips = {"situation": "Start with the context: where and when it happened.",
            "task": "Say what you were responsible for or what the goal was.",
            "action": "Describe the steps YOU took, using 'I'.",
            "result": "End with the real outcome or what you learned."}
    return {"found": found, "missing_tips": [tips[p] for p, ok in found.items() if not ok],
            "words": len(text.split())}


def interview_report(questions: list[dict], answers: dict, feedback: dict, role: str = "") -> dict:
    sections = []
    for i, q in enumerate(questions):
        part = {"heading": f"Q{i + 1} ({q['type']}): {q['question']}", "paragraphs": [], "bullets": []}
        if answers.get(i):
            part["paragraphs"].append(f"Your answer: {answers[i]}")
        fb = feedback.get(i)
        if fb:
            s = fb["scores"]
            part["paragraphs"].append(f"STAR scores - Situation {s['situation']}/10, Task {s['task']}/10, "
                                      f"Action {s['action']}/10, Result {s['result']}/10. {fb['summary']}")
            part["bullets"] = [f"Strength: {x}" for x in fb["strengths"]] + \
                              [f"Improve: {x}" for x in fb["improvements"]]
            if fb["improved_answer"]:
                part["paragraphs"].append(f"Improved sample answer: {fb['improved_answer']}")
        elif q["tip"]:
            part["paragraphs"].append(f"Tip: {q['tip']}")
        sections.append(part)
    return {"title": "Interview Practice", "subtitle": f"Target role: {role}" if role else "",
            "note": "Scores are AI estimates for practice. Sample answers use only your own facts.",
            "sections": sections}
