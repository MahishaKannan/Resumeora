"""Calendar page (instant, no AI): interviews, deadlines and follow-ups, with .ics export."""

from datetime import date
from html import escape

import streamlit as st

from components.ui import page_header, section
from services import activity
from services.calendar_service import (
    EVENT_ICONS,
    EVENT_TYPES,
    MAX_EVENTS,
    all_events,
    events_ics,
    month_grid,
    new_event,
    upcoming,
    validate_event,
)
from utils import app_state

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _shift(months: int):
    year, month = st.session_state.get("cal_year", date.today().year), st.session_state.get("cal_month", date.today().month)
    month += months
    year += (month - 1) // 12
    month = (month - 1) % 12 + 1
    st.session_state["cal_year"], st.session_state["cal_month"] = year, month


def _delete(event_id):
    app_state.put(app_state.EVENTS_KEY, [e for e in app_state.events() if e["id"] != event_id])


def _edit(event_id):
    event = next((e for e in app_state.events() if e["id"] == event_id), None)
    if not event:
        return
    st.session_state["cal_editing"] = event_id
    st.session_state["ev_title"], st.session_state["ev_type"] = event["title"], event["type"]
    st.session_state["ev_date"] = date.fromisoformat(event["date"])
    st.session_state["ev_time"] = event["time"]
    st.session_state["ev_duration"] = int(event["duration"] or 60)
    st.session_state["ev_location"], st.session_state["ev_notes"] = event["location"], event["notes"]


def render():
    page_header("Calendar", "Never miss", "Interviews, deadlines and follow-ups in one place. Job Tracker dates "
                "appear automatically. Export to Google Calendar or Outlook.", highlight="a date")
    events = all_events(app_state.events(), app_state.jobs())
    soon = upcoming(events)
    if soon:
        section("📅", "Next 14 days")
        for e in soon:
            when = f"{e['date']} {e['time']}".strip()
            st.markdown(f"{EVENT_ICONS[e['type']]} **{escape(e['title'])}** · {escape(when)}"
                        f"{' · ' + escape(e['location']) if e['location'] else ''}")

    editing = st.session_state.get("cal_editing")
    with st.expander("✏️ Edit event" if editing else "➕ Add an event", expanded=bool(editing)):
        c1, c2 = st.columns(2)
        c1.text_input("Title *", key="ev_title", max_chars=150)
        c2.selectbox("Type", EVENT_TYPES, key="ev_type")
        d1, d2, d3 = st.columns(3)
        d1.date_input("Date *", key="ev_date", format="YYYY-MM-DD")
        d2.text_input("Time (optional, 24h)", key="ev_time", placeholder="14:30", max_chars=5)
        d3.number_input("Minutes", 5, 1440, 60, step=15, key="ev_duration")
        st.text_input("Location or meeting link", key="ev_location", max_chars=300)
        st.text_area("Notes", key="ev_notes", height=70, max_chars=1000)
        if st.button("💾 Save event", key="ev_save", type="primary"):
            values = {k: st.session_state.get(f"ev_{k}") for k in ("title", "type", "time", "location", "notes")}
            values["date"] = st.session_state["ev_date"].isoformat() if st.session_state.get("ev_date") else ""
            values["duration"] = str(st.session_state.get("ev_duration", 60))
            event = new_event(id=editing or "", **values)
            errors = validate_event(event)
            stored = app_state.events()
            if not editing and len(stored) >= MAX_EVENTS:
                errors.append(f"You can keep up to {MAX_EVENTS} events.")
            if errors:
                for e in errors:
                    st.error(e)
            else:
                stored = [event if e["id"] == editing else e for e in stored] if editing else stored + [event]
                app_state.put(app_state.EVENTS_KEY, stored)
                st.session_state.pop("cal_editing", None)
                for k in ("ev_title", "ev_time", "ev_location", "ev_notes"):
                    st.session_state.pop(k, None)
                activity.log("📅", "Saved a calendar event")
                st.rerun()

    year = st.session_state.setdefault("cal_year", date.today().year)
    month = st.session_state.setdefault("cal_month", date.today().month)
    c1, c2, c3 = st.columns([1, 3, 1], vertical_alignment="center")
    c1.button("⬅️", key="cal_prev", on_click=_shift, args=(-1,), width="stretch", help="Previous month")
    c2.markdown(f'<div class="rz-cal-title">{MONTHS[month - 1]} {year}</div>', unsafe_allow_html=True)
    c3.button("➡️", key="cal_next", on_click=_shift, args=(1,), width="stretch", help="Next month")
    head = "".join(f"<th>{d}</th>" for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"))
    rows = ""
    today = date.today().isoformat()
    for week in month_grid(year, month, events):
        cells = ""
        for day in week:
            items = "".join(f'<div class="rz-cal-ev rz-ev-{e["type"].split()[0].lower()}">{EVENT_ICONS[e["type"]]} '
                            f'{escape(e["title"][:28])}</div>' for e in day["events"][:3])
            more = f'<div class="rz-cal-more">+{len(day["events"]) - 3} more</div>' if len(day["events"]) > 3 else ""
            cls = " rz-today" if day["date"] == today else ""
            cells += (f'<td class="rz-cal-day{cls}"><div class="rz-cal-num">{day["day"] or ""}</div>{items}{more}</td>'
                      if day["day"] else '<td class="rz-cal-empty"></td>')
        rows += f"<tr>{cells}</tr>"
    st.markdown(f'<div class="rz-cal-wrap"><table class="rz-cal"><thead><tr>{head}</tr></thead><tbody>{rows}'
                "</tbody></table></div>", unsafe_allow_html=True)

    own = app_state.events()
    if own:
        section("🗂️", "Your events")
        for e in sorted(own, key=lambda x: (x["date"], x["time"])):
            c1, c2, c3 = st.columns([6, 1, 1], vertical_alignment="center")
            c1.markdown(f"{EVENT_ICONS[e['type']]} **{escape(e['title'])}** · {e['date']} {e['time']}")
            c2.button("✏️", key=f"ev_edit_{e['id']}", on_click=_edit, args=(e["id"],), help="Edit")
            c3.button("🗑️", key=f"ev_del_{e['id']}", on_click=_delete, args=(e["id"],), help="Delete")
    if events:
        st.download_button("📆 Export calendar (.ics)", data=events_ics(events), file_name="resumeora_calendar.ics",
                           mime="text/calendar", key="cal_ics", width="stretch",
                           help="Import into Google Calendar (Settings > Import) or open with Outlook.")
    else:
        st.caption("No events yet. Add one above, or add follow-up dates in the Job Tracker.")
