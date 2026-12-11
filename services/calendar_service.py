"""
Career calendar (instant, no AI): interviews, deadlines and follow-ups.

Events are plain dicts in st.session_state["rz_events"]. Follow-up and
interview dates from the Job Tracker are shown automatically. The whole
calendar can be exported as an .ics file (RFC 5545), which Google
Calendar, Outlook and Apple Calendar can import.
"""

import calendar as _calendar
import uuid
from datetime import date, datetime, time, timedelta, timezone

from services.job_tracker import parse_date

EVENT_TYPES = ["Interview", "Application deadline", "Follow-up", "Networking", "Other"]
EVENT_ICONS = {"Interview": "🗣️", "Application deadline": "⏰", "Follow-up": "📨", "Networking": "🤝",
               "Other": "📌"}
EVENT_FIELDS = ["id", "title", "type", "date", "time", "duration", "location", "notes", "job_id"]
MAX_EVENTS = 300


def new_event(**values) -> dict:
    event = {field: "" for field in EVENT_FIELDS}
    event.update({k: str(v).strip() for k, v in values.items() if k in EVENT_FIELDS and v is not None})
    event["id"] = event["id"] or uuid.uuid4().hex[:10]
    event["type"] = event["type"] if event["type"] in EVENT_TYPES else "Other"
    event["duration"] = event["duration"] or "60"
    return event


def validate_event(event: dict) -> list[str]:
    errors = []
    if not event.get("title"):
        errors.append("Event title is required.")
    if parse_date(event.get("date", "")) is None:
        errors.append("Event date must be a date like 2026-12-31.")
    if event.get("time"):
        try:
            time.fromisoformat(event["time"])
        except ValueError:
            errors.append("Time must look like 14:30.")
    if not str(event.get("duration", "60")).isdigit() or not 5 <= int(event.get("duration") or 60) <= 1440:
        errors.append("Duration must be between 5 and 1440 minutes.")
    for field in ("title", "location", "notes"):
        if len(event.get(field, "")) > 1000:
            errors.append(f"{field.capitalize()} is too long.")
    return errors


def tracker_events(jobs: list[dict]) -> list[dict]:
    """Follow-up and interview dates from the Job Tracker, as read-only events."""
    events = []
    for job in jobs:
        label = f"{job.get('role', '')} at {job.get('company', '')}".strip()
        if parse_date(job.get("follow_up_on", "")) and job.get("status") not in ("Offer", "Rejected"):
            events.append(new_event(id=f"fu-{job['id']}", title=f"Follow up: {label}", type="Follow-up",
                                    date=job["follow_up_on"], job_id=job["id"]))
        if parse_date(job.get("interview_on", "")):
            events.append(new_event(id=f"iv-{job['id']}", title=f"Interview: {label}", type="Interview",
                                    date=job["interview_on"], job_id=job["id"]))
    return events


def all_events(events: list[dict], jobs: list[dict]) -> list[dict]:
    merged = list(events) + tracker_events(jobs)
    return sorted(merged, key=lambda e: (e["date"], e.get("time") or "99:99", e["title"]))


def upcoming(events: list[dict], today: date | None = None, days: int = 14) -> list[dict]:
    today = today or date.today()
    return [e for e in events if (d := parse_date(e["date"])) and today <= d <= today + timedelta(days=days)]


def month_grid(year: int, month: int, events: list[dict]) -> list[list[dict]]:
    """Weeks (Monday first) of {"day": n or 0, "date": iso, "events": [...]}."""
    by_day = {}
    for event in events:
        by_day.setdefault(event["date"], []).append(event)
    weeks = []
    for week in _calendar.Calendar(firstweekday=0).monthdayscalendar(year, month):
        row = []
        for day in week:
            iso = date(year, month, day).isoformat() if day else ""
            row.append({"day": day, "date": iso, "events": by_day.get(iso, []) if day else []})
        weeks.append(row)
    return weeks


# ---------- .ics export (RFC 5545) ----------

def _escape(text: str) -> str:
    return (str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def _fold(line: str) -> str:
    """Lines longer than 75 octets are folded with CRLF + space (RFC 5545 3.1)."""
    data = line.encode("utf-8")
    if len(data) <= 75:
        return line
    parts, current = [], b""
    for char in line:
        encoded = char.encode("utf-8")
        if len(current) + len(encoded) > (75 if not parts else 74):
            parts.append(current.decode("utf-8"))
            current = b""
        current += encoded
    parts.append(current.decode("utf-8"))
    return "\r\n ".join(parts)


def events_ics(events: list[dict], now: datetime | None = None) -> bytes:
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Resumeora//Career Calendar//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Resumeora career calendar"]
    for event in events:
        day = parse_date(event["date"])
        if not day:
            continue
        lines += ["BEGIN:VEVENT", f"UID:{event['id']}@resumeora.app", f"DTSTAMP:{stamp}"]
        if event.get("time"):
            start = datetime.combine(day, time.fromisoformat(event["time"]))
            end = start + timedelta(minutes=int(event.get("duration") or 60))
            # Floating local time: shown at the same clock time in the user's own calendar.
            lines += [f"DTSTART:{start.strftime('%Y%m%dT%H%M%S')}", f"DTEND:{end.strftime('%Y%m%dT%H%M%S')}"]
        else:
            lines += [f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
                      f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}"]
        lines.append(f"SUMMARY:{_escape(event['title'])}")
        lines.append(f"CATEGORIES:{_escape(event['type'])}")
        if event.get("location"):
            lines.append(f"LOCATION:{_escape(event['location'])}")
        if event.get("notes"):
            lines.append(f"DESCRIPTION:{_escape(event['notes'])}")
        if event["type"] in ("Interview", "Application deadline"):
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape(event['title'])}",
                      "TRIGGER:-P1D", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")
