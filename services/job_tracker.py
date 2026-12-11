"""
Job Tracker (instant, no AI): a simple pipeline of job applications.

Each job is a plain dict (see new_job()). Jobs live in
st.session_state["rz_jobs"] for this visit and are included in
Download My Data, so nothing is lost between visits.
"""

import csv
import io
import uuid
from datetime import date, datetime

STATUSES = ["Wishlist", "Applied", "Interview", "Offer", "Rejected"]
STATUS_ICONS = {"Wishlist": "⭐", "Applied": "📨", "Interview": "🗣️", "Offer": "🎉", "Rejected": "🗂️"}
JOB_FIELDS = ["id", "company", "role", "status", "location", "url", "salary", "applied_on", "follow_up_on",
              "interview_on", "contact", "notes", "job_description", "created"]
MAX_JOBS = 200
CSV_COLUMNS = ["company", "role", "status", "location", "url", "salary", "applied_on", "follow_up_on",
               "interview_on", "contact", "notes"]


def new_job(**values) -> dict:
    job = {field: "" for field in JOB_FIELDS}
    job.update({k: str(v).strip() for k, v in values.items() if k in JOB_FIELDS and v is not None})
    job["id"] = job["id"] or uuid.uuid4().hex[:10]
    job["status"] = job["status"] if job["status"] in STATUSES else "Wishlist"
    job["created"] = job["created"] or datetime.now().strftime("%Y-%m-%d %H:%M")
    return job


def validate_job(job: dict) -> list[str]:
    errors = []
    if not job.get("company"):
        errors.append("Company name is required.")
    if not job.get("role"):
        errors.append("Job title is required.")
    if job.get("url"):
        from utils.validators import link_problem
        problem = link_problem(job["url"])
        if problem:
            errors.append(f"Job link {problem}.")
    for field, label in (("applied_on", "Applied date"), ("follow_up_on", "Follow-up date"),
                         ("interview_on", "Interview date")):
        if job.get(field) and parse_date(job[field]) is None:
            errors.append(f"{label} must be a date like 2026-12-31.")
    for field in JOB_FIELDS:
        if len(str(job.get(field, ""))) > (8000 if field == "job_description" else 1000):
            errors.append(f"{field.replace('_', ' ').capitalize()} is too long.")
    return errors


def parse_date(text: str):
    try:
        return date.fromisoformat(str(text).strip())
    except (TypeError, ValueError):
        return None


def by_status(jobs: list[dict]) -> dict:
    board = {status: [] for status in STATUSES}
    for job in jobs:
        board[job["status"] if job["status"] in STATUSES else "Wishlist"].append(job)
    return board


def move(jobs: list[dict], job_id: str, status: str) -> list[dict]:
    if status not in STATUSES:
        raise ValueError("Unknown status.")
    return [{**job, "status": status} if job["id"] == job_id else job for job in jobs]


def follow_ups(jobs: list[dict], today: date | None = None) -> dict:
    """Jobs whose follow-up date is overdue, today or within the next 7 days (not closed ones)."""
    today = today or date.today()
    result = {"overdue": [], "today": [], "soon": []}
    for job in jobs:
        when = parse_date(job.get("follow_up_on", ""))
        if not when or job["status"] in ("Offer", "Rejected"):
            continue
        days = (when - today).days
        if days < 0:
            result["overdue"].append(job)
        elif days == 0:
            result["today"].append(job)
        elif days <= 7:
            result["soon"].append(job)
    return result


def _csv_safe(value: str) -> str:
    """Stop spreadsheet apps from treating text as a formula (CSV injection)."""
    value = str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def jobs_csv(jobs: list[dict]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([c.replace("_", " ").title() for c in CSV_COLUMNS])
    for job in jobs:
        writer.writerow([_csv_safe(job.get(column, "")) for column in CSV_COLUMNS])
    return buffer.getvalue().encode("utf-8-sig")  # BOM so Excel opens it with the right characters


def stats(jobs: list[dict]) -> dict:
    board = by_status(jobs)
    return {status: len(items) for status, items in board.items()} | {"Total": len(jobs)}
