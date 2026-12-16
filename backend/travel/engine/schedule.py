"""When should a release alert fire next?"""
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


def _zone(name):
    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def next_release(params: dict, after=None):
    """Next moment for a release alert, as an aware datetime (or None when finished).

    params:
      at:      ISO datetime for one-off alerts
      repeat:  "none" | "monthly" | "weekly"
      days:    [1, 15] (day of month) or [0..6] (weekday, Monday=0)
      time:    "11:00"  (local time in params["tz"])
      tz:      IANA zone, e.g. "Europe/London"
      lead_minutes: email this many minutes early (default 0)
    """
    after = after or timezone.now()
    lead = timedelta(minutes=int(params.get("lead_minutes") or 0))
    repeat = params.get("repeat") or "none"
    if repeat == "none":
        at = datetime.fromisoformat(params["at"]) if params.get("at") else None
        if at and timezone.is_naive(at):
            at = at.replace(tzinfo=_zone(params.get("tz")))
        return at - lead if at and at - lead > after else None

    tz = _zone(params.get("tz"))
    hh, mm = (int(x) for x in (params.get("time") or "09:00").split(":")[:2])
    days = sorted({int(d) for d in params.get("days") or []})
    if not days:
        return None
    local = after.astimezone(tz)
    for offset in range(0, 400):
        day = (local + timedelta(days=offset)).date()
        hit = day.day in days if repeat == "monthly" else day.weekday() in days
        if hit:
            moment = datetime.combine(day, time(hh, mm), tzinfo=tz) - lead
            if moment > after:
                return moment
    return None


def rail_release_date(travel_date, weeks_ahead=12):
    """Advance fares usually open about 12 weeks before travel (varies by operator)."""
    return travel_date - timedelta(weeks=weeks_ahead)
