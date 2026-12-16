"""Minimal iCalendar export for events you applied to."""
from datetime import timedelta, timezone as dt_timezone

from django.utils import timezone


def _escape(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", "\\n")


def _fmt(dt):
    return dt.astimezone(dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_calendar(applications, name="Apply4Me events"):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Apply4Me//Events//EN", "CALSCALE:GREGORIAN",
             f"X-WR-CALNAME:{_escape(name)}"]
    now = _fmt(timezone.now())
    for app in applications:
        if not app.event_start:
            continue
        end = app.event_end or app.event_start + timedelta(hours=2)
        lines += [
            "BEGIN:VEVENT", f"UID:apply4me-{app.pk}@apply4me", f"DTSTAMP:{now}",
            f"DTSTART:{_fmt(app.event_start)}", f"DTEND:{_fmt(end)}",
            f"SUMMARY:{_escape(app.event_title or 'Event')}",
            f"LOCATION:{_escape(app.event_location)}",
            f"DESCRIPTION:{_escape('Applied with Apply4Me. ' + app.url)}",
            f"URL:{app.url}", "BEGIN:VALARM", "TRIGGER:-PT2H", "ACTION:DISPLAY",
            f"DESCRIPTION:{_escape(app.event_title)} starts in 2 hours", "END:VALARM", "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
