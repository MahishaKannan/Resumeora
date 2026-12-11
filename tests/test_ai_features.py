"""
Tests for the Gemini-powered coach features, using a FAKE Gemini.

Each fake answer is controlled by the test. Several fake answers deliberately
contain invented claims (numbers, awards, skills the user never listed) to
prove that the fact checker removes them before the user sees anything.
No internet or API key is needed.
"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.ai_service import AIServiceError  # noqa: E402
from services.ai_tasks import FACT_RULES, profile_for_ai  # noqa: E402
from services.ats_review import REVIEWER_ROLES, ai_panel  # noqa: E402
from services.bullet_improver import improve_bullet  # noqa: E402
from services.career_messages import generate_messages  # noqa: E402
from services.cover_letter_ai import generate_letter, highlight_options  # noqa: E402
from services.interview_coach import evaluate_answer, generate_questions, quick_star_check  # noqa: E402
from services.resume_generator import draft_resume, generate_resume  # noqa: E402
from services.resume_import import ai_parse  # noqa: E402
from services.skills_ai import ai_skill_advice  # noqa: E402
from utils.sample_profile import sample_profile  # noqa: E402


def fake(answer):
    """A fake Gemini that records what it was sent and returns `answer`."""

    def ai_call(prompt, system_instruction, response_schema):
        ai_call.prompt, ai_call.instruction, ai_call.schema = prompt, system_instruction, response_schema
        return answer if isinstance(answer, str) else json.dumps(answer)

    return ai_call


# ---------- shared rules ----------

def test_ai_never_receives_contact_details():
    sent = json.dumps(profile_for_ai(sample_profile()))
    for private in ("riya.sharma@example.com", "+91 90000 12345", "https://github.com/riya-sample"):
        assert private not in sent
    assert "Sales Dashboard" in sent


def test_every_task_carries_the_fact_rules():
    call = fake({"options": ["Developed a dashboard that summarises monthly sales by region."]})
    improve_bullet("Built a dashboard", "Sales Dashboard Python Pandas Power BI monthly sales region",
                   sample_profile(), ai_call=call)
    assert FACT_RULES.strip()[:40] in call.instruction


def test_invalid_json_from_gemini_gives_friendly_error():
    with pytest.raises(AIServiceError, match="invalid answer"):
        generate_questions(sample_profile(), ai_call=fake("not json at all"))


# ---------- skills ----------

def test_skill_advice_never_suggests_skills_the_user_has():
    answer = {"job_skills": ["Python", "Tableau"],
              "suggested": [{"name": "Python", "reason": "x"}, {"name": "Tableau", "reason": "Listed in the job",
                                                                 "priority": "High"},
                            {"name": "Tableau", "reason": "duplicate"}],
              "roadmap": [{"title": "Learn Tableau basics", "skills": ["Tableau"], "activities": ["Build one chart"],
                           "weeks": 99}],
              "resources": ["Tableau free training videos", "https://example.com/spam"]}
    result = ai_skill_advice(sample_profile(), "Python and Tableau required", ai_call=fake(answer))
    assert [s["name"] for s in result["suggested"]] == ["Tableau"]
    assert "Python" in result["have"] and "Tableau" in result["missing"]
    assert result["roadmap"][0]["weeks"] == 12
    assert result["resources"] == ["Tableau free training videos"]


def test_empty_skill_advice_is_an_error():
    with pytest.raises(AIServiceError):
        ai_skill_advice(sample_profile(), "", ai_call=fake({}))


# ---------- ATS / HR panel ----------

def test_panel_keeps_fixed_roles_and_removes_invented_strengths():
    profile = sample_profile()
    resume = draft_resume(profile)
    answer = {"reviewers": [
        {"role": "Someone", "score": 140, "verdict": "Clear resume.",
         "strengths": ["Built a sales dashboard with Power BI.", "Won a national award in 2024."],
         "concerns": ["No measurable results."], "suggestions": ["Add outcomes you can prove."]},
        {"role": "x", "score": 70, "verdict": "Good fit.", "strengths": [], "concerns": [], "suggestions": []},
    ]}
    panel = ai_panel(resume, profile, ai_call=fake(answer))
    assert [r["role"] for r in panel["reviewers"]] == list(REVIEWER_ROLES)
    assert panel["reviewers"][0]["score"] == 100
    assert panel["reviewers"][0]["strengths"] == ["Built a sales dashboard with Power BI."]
    assert any("award" in r.lower() for r in panel["removed"])


def test_empty_panel_is_an_error():
    with pytest.raises(AIServiceError):
        ai_panel(draft_resume(sample_profile()), sample_profile(), ai_call=fake({"reviewers": []}))


# ---------- interview coach ----------

def test_questions_are_deduplicated_and_typed():
    answer = {"questions": [{"type": "technical", "question": "How would you clean a messy CSV file?"},
                            {"type": "technical", "question": "How would you clean a messy CSV file?"},
                            {"type": "?", "question": "Short?"},
                            {"type": "Behavioural", "question": "Tell me about a time you worked in a team."}]}
    questions = generate_questions(sample_profile(), count=3, ai_call=fake(answer))
    assert len(questions) == 2 and questions[0]["type"] == "Technical"


def test_star_feedback_clamps_scores_and_fact_checks_improved_answer():
    answer = {"situation": 12, "task": 5, "action": -3, "result": 6, "summary": "Good start.",
              "improved_answer": "During my internship I prepared weekly Excel reports. "
                                 "This increased sales by 40%."}
    result = evaluate_answer(sample_profile(), "Tell me about your internship.",
                             "In my internship I prepared weekly Excel reports for the operations team.",
                             ai_call=fake(answer))
    assert result["scores"] == {"situation": 10, "task": 5, "action": 0, "result": 6}
    assert result["total"] == 52
    assert "40%" not in result["improved_answer"] and result["removed"]


def test_short_interview_answer_is_rejected_before_calling_gemini():
    with pytest.raises(ValueError):
        evaluate_answer(sample_profile(), "Q?", "Too short", ai_call=fake({}))


def test_quick_star_check_finds_missing_parts():
    result = quick_star_check("During my project I built a dashboard.")
    assert result["found"]["situation"] and result["found"]["action"] and not result["found"]["result"]
    assert result["missing_tips"]


# ---------- career messages ----------

def test_headline_with_invented_claim_is_dropped():
    answer = {"messages": [{"body": "Data Analyst | Python, SQL, Power BI"},
                           {"body": "Data Analyst who served 5,000 users"}]}
    result = generate_messages(sample_profile(), "LinkedIn headline", {}, ai_call=fake(answer))
    assert [m["body"] for m in result["messages"]] == ["Data Analyst | Python, SQL, Power BI"]
    assert result["removed"]


def test_email_keeps_paragraphs_and_removes_invented_lines():
    body = ("Dear Hiring Team,\n\nI am applying for the Data Analyst role at Sample Corp. "
            "I built a Sales Dashboard.\nI won a national award.\n\nBest regards,\nRiya Sharma")
    answer = {"messages": [{"subject": "Application  for Data Analyst", "body": body}]}
    result = generate_messages(sample_profile(), "Job application email",
                               {"company": "Sample Corp", "job_title": "Data Analyst"}, ai_call=fake(answer))
    message = result["messages"][0]
    assert message["subject"] == "Application for Data Analyst"
    assert "award" not in message["body"] and "\n\n" in message["body"] and "Sample Corp" in message["body"]


def test_unknown_message_type_is_rejected():
    with pytest.raises(ValueError):
        generate_messages(sample_profile(), "Poem", {}, ai_call=fake({}))


# ---------- cover letter ----------

def test_letter_requires_company_and_role():
    with pytest.raises(ValueError):
        generate_letter(sample_profile(), {"company": "", "role": "Data Analyst"}, ai_call=fake({}))


def test_letter_is_fact_checked_and_counted():
    answer = {"opening": "I am excited to apply for the Data Analyst role at Sample Corp.",
              "body": ["I built a Sales Dashboard using Python and Pandas.", "I increased sales by 40%."],
              "closing": "Thank you for your time."}
    letter = generate_letter(sample_profile(), {"company": "Sample Corp", "role": "Data Analyst"},
                             highlights=["Sales Dashboard"], ai_call=fake(answer))
    assert "40%" not in letter["body"] and letter["removed"]
    assert letter["words"] == sum(len(x.split()) for x in (letter["opening"], letter["body"], letter["closing"]))


def test_letter_highlights_come_from_the_profile():
    options = highlight_options(sample_profile())
    assert any("Sales Dashboard" in o for o in options) and any("Data Intern" in o for o in options)


# ---------- bullet improver ----------

def test_bullet_options_with_new_numbers_are_removed():
    answer = {"options": ["Built a dashboard that summarises monthly sales by region with Power BI.",
                          "Built a dashboard used by 500 users.", "Built a dashboard"]}
    result = improve_bullet("Built a dashboard", "Sales Dashboard Python Pandas Power BI monthly sales region",
                            sample_profile(), ai_call=fake(answer))
    assert result["options"] == ["Built a dashboard that summarises monthly sales by region with Power BI."]
    assert any("500" in r for r in result["removed"])


def test_no_safe_bullet_option_keeps_the_original():
    with pytest.raises(AIServiceError, match="unchanged"):
        improve_bullet("Built a dashboard", "Sales Dashboard", sample_profile(),
                       ai_call=fake({"options": ["Led a team of 12 engineers."]}))


# ---------- resume import with Gemini ----------

def test_ai_parse_drops_values_not_in_the_file():
    text = ("Riya Sharma\nriya.sharma@example.com\nSkills\nPython, SQL\nProjects\nSales Dashboard - Power BI\n"
            "Built a dashboard for monthly sales.")
    answer = {"name": "Riya Sharma", "email": "riya.sharma@example.com", "college": "Harvard University",
              "technical_skills": ["Python", "SQL", "Kubernetes"],
              "projects": [{"name": "Sales Dashboard", "technologies": "Power BI",
                            "description": "Built a dashboard for monthly sales."}]}
    profile, notes = ai_parse(text, ai_call=fake(answer))
    assert profile["personal"]["name"] == "Riya Sharma"
    assert profile["education"]["college"] == ""
    assert profile["skills"]["technical"] == ["Python", "SQL"]
    assert any("left out" in n for n in notes)


# ---------- targeted resume ----------

def test_targeted_resume_reports_keywords_without_adding_missing_skills():
    profile = sample_profile()
    answer = {"summary": "Data analyst student who builds dashboards with Python and Power BI.",
              "projects": [{"index": 0, "bullets": ["Built a sales dashboard with Python and Power BI."]}],
              "experience": [{"index": 0, "bullets": ["Prepared weekly Excel reports for the operations team."]}],
              "missing_information": ["Add the outcome of the Sales Dashboard if you know it."]}
    call = fake(answer)
    resume = generate_resume(profile, call, job={"title": "Data Analyst", "company": "Sample Corp",
                                                 "description": "We need Python, SQL, Tableau and AWS."})
    target = resume["target_job"]
    assert {"Python", "SQL"} <= set(target["matched"]) and {"Tableau", "AWS"} <= set(target["missing"])
    assert "Tableau" not in resume["skills"]["technical"] and "AWS" not in resume["skills"]["technical"]
    assert resume["missing_information"]
    assert "target_job" in call.prompt


def test_draft_resume_needs_no_ai_and_is_marked_as_draft():
    resume = draft_resume(sample_profile())
    assert resume["draft"] is True and resume["personal"]["name"] == "Riya Sharma"
