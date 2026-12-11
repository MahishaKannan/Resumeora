"""
Instant tools (no AI): keywords, job match, ATS checks, resume checker,
profile strength, job tracker, calendar (.ics), versions, portfolio and
resume import. Fictional data only.
"""

import io
import json
import os
import sys
import zipfile
from datetime import date

import pytest
from docx import Document

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import calendar_service as cal  # noqa: E402
from services import job_tracker as jt  # noqa: E402
from services.ats_review import ats_report, ats_score, run_checks  # noqa: E402
from services.job_match import analyse_match, match_report, split_requirements  # noqa: E402
from services.keywords import (  # noqa: E402
    extract_keywords,
    find_skills,
    highlight_html,
    keyword_match,
    partly_contains,
)
from services.portfolio import build_css, build_html, build_zip  # noqa: E402
from services.profile_strength import profile_strength, section_completion  # noqa: E402
from services.resume_checker import check_resume, checker_report, grade_bullet  # noqa: E402
from services.resume_generator import draft_resume  # noqa: E402
from services.resume_import import ResumeImportError, extract_text, parse_text  # noqa: E402
from services.versions import add_version, changed_sections, compare, make_version  # noqa: E402
from tests.sample_data import make_profile_v2  # noqa: E402
from utils.sample_profile import sample_profile  # noqa: E402
from utils.validators import validate_profile  # noqa: E402

JD = """Data Analyst
Requirements:
- Strong SQL and Python
- Power BI or Tableau dashboards
- Statistics
Nice to have:
- AWS
- Machine Learning"""


# ---------- Keywords ----------

def test_find_skills_handles_symbols_and_short_names():
    assert find_skills("We use C++, Node.js and CI/CD") == ["C++", "Node.js", "CI/CD"]
    assert "R" not in find_skills("a regular role")  # single letters must match exactly
    assert "Go" not in find_skills("go to the office")


def test_extract_keywords_puts_skills_first():
    keywords = extract_keywords(JD)
    assert keywords[:2] == ["Python", "SQL"]
    assert "Tableau" in keywords and "AWS" in keywords


def test_keyword_match_scores_and_partial_words():
    result = keyword_match("Built monthly forecasts with Python", ["Python", "Forecasting", "AWS"])
    assert result["matched"] == ["Python"] and result["partial"] == ["Forecasting"] and result["missing"] == ["AWS"]
    assert result["score"] == 50


def test_skill_names_never_count_as_partial_matches():
    assert not partly_contains("designed tables", "Tableau")


def test_highlight_escapes_html_and_marks_words():
    html = highlight_html("<b>Python</b> & SQL", ["Python", "SQL"])
    assert "&lt;b&gt;" in html and '<mark class="rz-kw-hit">Python</mark>' in html


# ---------- Job match ----------

def test_split_requirements_by_cue_headings():
    required, nice = split_requirements(JD)
    assert "SQL" in required and "AWS" in nice and "AWS" not in required


def test_job_match_weights_required_seventy_percent():
    result = analyse_match(make_profile_v2(), "Requirements:\n- Python\n- SQL\nNice to have:\n- Docker")
    assert result["have_required"] == ["Python", "SQL"] and result["missing_nice"] == ["Docker"]
    assert result["score"] == 70 and result["level"] == "Good match"


def test_job_match_with_no_known_skills_is_zero_and_explains():
    result = analyse_match(make_profile_v2(), "We want a kind and curious person who likes people.")
    assert result["score"] == 0 and result["recommendations"]


def test_job_match_report_says_it_is_an_estimate():
    report = match_report(analyse_match(make_profile_v2(), JD), "Data Analyst")
    assert "estimate" in report["note"] and report["sections"][1]["table"][0] == ["Skill", "In your profile?"]


# ---------- ATS checks ----------

def test_ats_has_fifteen_checks_and_skips_keywords_without_a_job():
    checks = run_checks(draft_resume(make_profile_v2()), "Classic ATS")
    assert len(checks) == 15
    assert checks[-1]["status"] == "skip"
    assert 0 <= ats_score(checks) <= 100


def test_ats_flags_missing_contact_and_first_person():
    resume = draft_resume(make_profile_v2())
    resume["personal"]["email"] = ""
    resume["summary"] = "I am a developer and my goal is to learn."
    checks = {c["name"]: c["status"] for c in run_checks(resume, "Classic ATS")}
    assert checks["Email address"] == "fail" and checks["No first-person words"] == "warn"


def test_ats_keyword_check_uses_the_job_description():
    checks = run_checks(draft_resume(make_profile_v2()), "Classic ATS", JD)
    assert checks[-1]["name"] == "Job keywords" and checks[-1]["status"] != "skip"


def test_ats_report_lists_all_checks():
    checks = run_checks(draft_resume(make_profile_v2()), "Creative Professional")
    report = ats_report(checks)
    assert len(report["sections"][0]["table"]) == 16 and "estimates" in report["note"]


# ---------- Resume checker ----------

def test_strong_bullet_gets_a_high_grade():
    result = grade_bullet("Built a Streamlit dashboard in Python that reduced weekly report time by 3 hours.")
    assert result["grade"] in ("A", "B") and not result["weak"]


def test_weak_bullet_gets_issues_and_never_invents_numbers():
    result = grade_bullet("I was responsible for various things")
    assert result["grade"] in ("D", "F") and result["weak"]
    assert any("responsible for" in issue for issue in result["issues"])
    assert any("ONLY if it is true" in tip for tip in result["tips"])


def test_check_resume_grades_every_bullet():
    result = check_resume(draft_resume(make_profile_v2()))
    assert len(result["bullets"]) >= 2 and result["grade"] in "ABCDF"
    assert checker_report(result)["sections"][2]["heading"] == "Action verb bank"


# ---------- Profile strength ----------

def test_profile_strength_points_add_up_and_give_tips():
    assert profile_strength(sample_profile())["score"] == 100
    empty = profile_strength({})
    assert empty["score"] == 0 and len(empty["tips"]) == empty["total"]


def test_section_completion_values_are_percentages():
    values = section_completion(make_profile_v2())
    assert set(values) >= {"Personal", "Skills", "Projects"} and all(0 <= v <= 100 for v in values.values())


def test_sample_profile_is_valid_and_fictional():
    profile = sample_profile()
    assert validate_profile(profile) == []
    assert profile["personal"]["email"].endswith("@example.com")


# ---------- Job tracker ----------

def test_new_job_defaults_and_validation():
    job = jt.new_job(company="Sample Corp", role="Analyst", status="Nope")
    assert job["status"] == "Wishlist" and len(job["id"]) == 10
    assert jt.validate_job(job) == []
    bad = jt.new_job(company="", role="X", url="javascript:alert(1)", follow_up_on="tomorrow")
    errors = " ".join(jt.validate_job(bad))
    assert "Company name is required" in errors and "Job link" in errors and "Follow-up date" in errors


def test_board_move_and_stats():
    jobs = [jt.new_job(company="A", role="R"), jt.new_job(company="B", role="R", status="Applied")]
    jobs = jt.move(jobs, jobs[0]["id"], "Interview")
    assert [j["company"] for j in jt.by_status(jobs)["Interview"]] == ["A"]
    assert jt.stats(jobs)["Total"] == 2 and jt.stats(jobs)["Applied"] == 1
    with pytest.raises(ValueError):
        jt.move(jobs, jobs[0]["id"], "Hired")


def test_follow_up_reminders_skip_closed_jobs():
    today = date(2026, 12, 10)
    jobs = [jt.new_job(company="Late", role="R", follow_up_on="2026-12-01"),
            jt.new_job(company="Now", role="R", follow_up_on="2026-12-10"),
            jt.new_job(company="Soon", role="R", follow_up_on="2026-12-15"),
            jt.new_job(company="Closed", role="R", follow_up_on="2026-12-01", status="Rejected")]
    due = jt.follow_ups(jobs, today)
    assert [j["company"] for j in due["overdue"]] == ["Late"]
    assert [j["company"] for j in due["today"]] == ["Now"] and [j["company"] for j in due["soon"]] == ["Soon"]


def test_csv_export_has_header_and_blocks_formula_injection():
    text = jt.jobs_csv([jt.new_job(company="=HYPERLINK(1)", role="Analyst")]).decode("utf-8-sig")
    assert text.splitlines()[0].startswith("Company,Role,Status")
    assert "'=HYPERLINK(1)" in text


# ---------- Calendar ----------

def test_event_validation():
    assert cal.validate_event(cal.new_event(title="Interview", date="2026-12-20", time="14:30")) == []
    errors = " ".join(cal.validate_event(cal.new_event(title="", date="20/12", time="2pm", duration="0")))
    assert "title" in errors and "date" in errors and "Time" in errors and "Duration" in errors


def test_tracker_dates_become_events():
    job = jt.new_job(company="Sample Corp", role="Analyst", follow_up_on="2026-12-12", interview_on="2026-12-18")
    events = cal.tracker_events([job])
    assert {e["type"] for e in events} == {"Follow-up", "Interview"}


def test_month_grid_starts_on_monday_and_places_events():
    weeks = cal.month_grid(2026, 12, [cal.new_event(title="X", date="2026-12-10")])
    assert weeks[0][0]["day"] == 0 and weeks[0][1]["day"] == 1  # 1 Dec 2026 is a Tuesday
    day = next(d for w in weeks for d in w if d["date"] == "2026-12-10")
    assert day["events"][0]["title"] == "X"


def test_ics_export_follows_rfc5545():
    from datetime import datetime, timezone
    events = [cal.new_event(id="a1", title="Interview; Sample, Corp", type="Interview", date="2026-12-20",
                            time="14:30", duration="45", notes="Line 1\nLine 2"),
              cal.new_event(id="b2", title="Deadline", type="Application deadline", date="2026-12-22")]
    data = cal.events_ics(events, datetime(2026, 12, 10, tzinfo=timezone.utc)).decode("utf-8")
    assert data.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n") and data.endswith("END:VCALENDAR\r\n")
    assert "UID:a1@resumeora.app" in data and "DTSTAMP:20261210T000000Z" in data
    assert "DTSTART:20261220T143000" in data and "DTEND:20261220T151500" in data
    assert "DTSTART;VALUE=DATE:20261222" in data and "DTEND;VALUE=DATE:20261223" in data
    assert "SUMMARY:Interview\\; Sample\\, Corp" in data and "Line 1\\nLine 2" in data
    assert data.count("BEGIN:VALARM") == 2
    assert all(len(line.encode()) <= 75 for line in data.split("\r\n"))


def test_ics_folds_long_lines():
    data = cal.events_ics([cal.new_event(title="x" * 200, date="2026-12-20")]).decode()
    assert "\r\n " in data


# ---------- Versions ----------

def test_versions_compare_and_restore_data():
    v1 = make_version(make_profile_v2(), None, "First")
    changed = make_profile_v2()
    changed["skills"]["technical"].append("Docker")
    v2 = make_version(changed, None, "Second")
    versions = add_version(add_version([], v1), v2)
    assert versions[0]["label"] == "Second"
    result = compare(v1, v2)
    assert not result["same"] and any("Docker" in line for line in result["added"])
    assert changed_sections(v1, v2) == ["Skills"]
    assert compare(v1, v1)["same"]


def test_version_list_is_capped():
    versions = []
    for i in range(35):
        versions = add_version(versions, make_version(make_profile_v2(), None, f"V{i}"))
    assert len(versions) == 30 and versions[0]["label"] == "V34"


# ---------- Portfolio ----------

def test_portfolio_html_is_escaped_responsive_and_has_no_phone():
    profile = make_profile_v2()
    profile["projects"][0]["description"] = "<script>alert(1)</script>"
    html = build_html(profile)
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert 'name="viewport"' in html and profile["personal"]["phone"] not in html
    assert 'href="https://github.com/asha/resumeora"' in html and 'rel="noopener noreferrer"' in html


def test_portfolio_sections_can_be_chosen():
    html = build_html(make_profile_v2(), ["About", "Projects"])
    assert 'id="projects"' in html and 'id="experience"' not in html


def test_portfolio_zip_is_github_pages_ready():
    with zipfile.ZipFile(io.BytesIO(build_zip(make_profile_v2(), "Ocean"))) as archive:
        names = archive.namelist()
        assert {"portfolio/index.html", "portfolio/style.css", "portfolio/README.md", "portfolio/.nojekyll"} <= set(names)
        assert "GitHub Pages" in archive.read("portfolio/README.md").decode()
    assert "#38BDF8" in build_css("Ocean") and "@media (max-width: 600px)" in build_css("Ocean")


# ---------- Resume import ----------

RESUME_TEXT = """Asha Kumar
Python Developer
asha@example.com | +91 98765 43210 | linkedin.com/in/asha | github.com/asha

Summary
Final-year student who builds AI tools with Python.

Education
B.Tech Computer Science, ABC College of Engineering, 2027
CGPA: 8.6

Skills
Python, SQL, Streamlit, Git

Projects
Resumeora (Python, Streamlit)
- Built an AI resume generator.
- Added PDF export.

Experience
Generative AI Intern at Wyntrix Innovations | Dec 2026 - Feb 2027
- Building an AI resume generator using Gemini.

Certifications
Python Basics - Coursera 2025
"""


def test_parse_text_reads_every_section():
    profile, notes = parse_text(RESUME_TEXT)
    assert profile["personal"]["name"] == "Asha Kumar" and profile["personal"]["email"] == "asha@example.com"
    assert profile["personal"]["linkedin"] == "https://linkedin.com/in/asha"
    assert profile["career"]["target_role"] == "Python Developer"
    assert profile["education"]["graduation_year"] == "2027" and profile["education"]["cgpa"] == "8.6"
    assert profile["skills"]["technical"] == ["Python", "SQL", "Streamlit", "Git"]
    assert profile["projects"][0]["name"] == "Resumeora" and profile["projects"][0]["technologies"] == "Python, Streamlit"
    assert profile["experience"][0]["company"].startswith("Wyntrix")
    assert "Dec 2026 - Feb 2027" in profile["experience"][0]["duration"]
    assert profile["certifications"][0]["name"] == "Python Basics"
    assert any("check every field" in n for n in notes)


def test_extract_text_reads_docx_and_txt():
    doc = Document()
    for line in RESUME_TEXT.splitlines():
        doc.add_paragraph(line)
    buffer = io.BytesIO()
    doc.save(buffer)
    assert "Asha Kumar" in extract_text("cv.docx", buffer.getvalue())
    assert "Asha Kumar" in extract_text("cv.txt", RESUME_TEXT.encode())


def test_extract_text_reads_a_pdf():
    from services.export_files import make_exports
    pdf = make_exports(draft_resume(make_profile_v2()), "Classic ATS")["pdf"]
    assert "Asha Kumar" in extract_text("cv.pdf", pdf)


@pytest.mark.parametrize("name, data, message", [
    ("cv.exe", b"MZ\x90\x00" + b"x" * 100, "PDF, Word"),
    ("cv.txt", b"", "empty"),
    ("cv.txt", b"x" * 2_000_001, "2 MB"),
    ("cv.txt", b"hello\x00world " * 20, "plain text"),
    ("cv.txt", b"too short", "almost no text"),
    ("cv.pdf", b"%PDF-1.4 broken", "couldn't be read"),
    ("cv.docx", b"PK\x03\x04broken", "couldn't be read"),
])
def test_bad_files_are_rejected_with_friendly_messages(name, data, message):
    with pytest.raises(ResumeImportError, match=message):
        extract_text(name, data)


def test_import_drops_unsafe_links():
    profile, _ = parse_text(RESUME_TEXT + "\nPortfolio: javascript:alert(1)\n")
    assert "javascript" not in json.dumps(profile)


def test_duplicate_version_names_get_a_number():
    from services.versions import add_version
    first = {"id": "a", "label": "Before Sample Corp"}
    second = {"id": "b", "label": "Before Sample Corp"}
    third = {"id": "c", "label": "Before Sample Corp"}
    versions = add_version(add_version(add_version([], first), second), third)
    assert [v["label"] for v in versions] == ["Before Sample Corp (3)", "Before Sample Corp (2)", "Before Sample Corp"]
