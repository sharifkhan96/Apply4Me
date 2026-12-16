"""Run due watches: release alerts, flight deal checks, rail reminders."""
import logging
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo
from decimal import Decimal
from html import escape

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from applications.notifications import send_branded

from .engine import flights
from .engine.rail import cheapest_split, fare_lookup, fares_loaded
from .engine.schedule import next_release, rail_release_date
from .models import Watch

log = logging.getLogger(__name__)


def _link(watch):
    return f"{settings.FRONTEND_URL.rstrip('/')}/travel#watch-{watch.pk}"


def initial_next_check(watch, now=None):
    now = now or timezone.now()
    if watch.kind == Watch.Kind.RELEASE:
        return next_release(watch.params, after=now - timedelta(seconds=1))
    if watch.kind == Watch.Kind.RAIL:
        release = rail_release_date(date.fromisoformat(watch.params["travel_date"]),
                                    int(watch.params.get("weeks_ahead") or 12))
        moment = datetime.combine(release, time(8, 0), tzinfo=ZoneInfo("Europe/London"))
        return max(moment, now)
    return now  # flights: check right away


def run_release(watch, now):
    when = timezone.localtime(watch.next_check_at).strftime("%a %d %b, %H:%M")
    lead = int(watch.params.get("lead_minutes") or 0)
    body = (f"<b>{escape(watch.title)}</b> {'opens in ' + str(lead) + ' minutes' if lead else 'is open now'} "
            f"({when}). Go go go! Your details are saved, so the Apply4Me bookmarklet can fill the form in one click.")
    send_branded(watch.user, f"⏰ Now: {watch.title}", "It's time", body, "#e0559b",
                 button=("Open the page", watch.url) if watch.url else ("Open Apply4Me", _link(watch)),
                 footer_html="A release alert you set in Apply4Me.")
    watch.last_notified_at = now
    watch.next_check_at = next_release(watch.params, after=now + timedelta(seconds=30))
    watch.active = watch.next_check_at is not None
    watch.message = "Next alert: " + timezone.localtime(watch.next_check_at).strftime("%a %d %b, %H:%M") \
        if watch.active else "Done. This one-off alert has fired."


def run_flight(watch, now):
    hours = max(1, int(watch.params.get("check_every_hours") or 6))
    watch.next_check_at = now + timedelta(hours=hours)
    if date.fromisoformat(watch.params["depart_date"]) < date.today():
        watch.active = False
        watch.message = "The travel date has passed. Watch stopped."
        return
    if not flights.available():
        watch.message = "Add a DUFFEL_ACCESS_TOKEN on the server to check flight prices."
        return
    offer, errors = flights.search_window(watch.params)
    if not offer:
        watch.message = "No offers found this time." + (f" ({errors[0]})" if errors else "")
        return
    price = offer["price"]
    watch.history = (watch.history or [])[-59:] + [{"at": now.isoformat(), "price": str(price)}]
    is_new_low = watch.best_price is None or price < watch.best_price
    if is_new_low:
        watch.best_price, watch.currency = price, offer["currency"]
    watch.best_offer = {**offer, "price": str(price), "link": flights.google_flights_link(offer)}
    target = Decimal(str(watch.params["max_price"])) if watch.params.get("max_price") else None
    watch.message = f"Cheapest now: {offer['currency']} {price} with {offer['airline'] or 'an airline'}" \
                    f" on {offer['depart']} ({offer['origin']}→{offer['destination']})."
    under_target = target is not None and price <= target
    cheaper_than_last_alert = watch.last_notified_price is None or price < watch.last_notified_price
    if under_target and cheaper_than_last_alert:
        stops = "direct" if not offer["stops"] else f"{offer['stops']} stop{'s' if offer['stops'] > 1 else ''}"
        body = (f"<b>{offer['currency']} {price}</b> for {offer['origin']} → {offer['destination']} on "
                f"<b>{offer['depart']}</b>{' returning ' + offer['return'] if offer.get('return') else ''}"
                f" with {escape(offer['airline'] or 'an airline')} ({stops}). Your target was {offer['currency']} {target}.")
        send_branded(watch.user, f"✈️ Deal: {offer['origin']}→{offer['destination']} for {offer['currency']} {price}",
                     "Price dropped below your target", body, "#1f9d6b",
                     button=("See flights", watch.best_offer["link"]),
                     footer_html="Prices change fast and aren't held. Book soon if it works for you.")
        watch.last_notified_price, watch.last_notified_at = price, now


def run_rail(watch, now):
    p = watch.params
    travel = date.fromisoformat(p["travel_date"])
    if travel < date.today():
        watch.active = False
        watch.message = "The travel date has passed. Watch stopped."
        return
    split_html = ""
    if p.get("stations") and fares_loaded():
        result = cheapest_split(p["stations"], fare_lookup(p.get("railcard", "")))
        if result:
            watch.best_offer = result
            watch.best_price, watch.currency = Decimal(result["total"]), "GBP"
            if result["is_split"] and Decimal(result["saving"]) > 0:
                legs = " + ".join(f"{leg['from']}→{leg['to']} £{leg['price']}" for leg in result["legs"])
                split_html = f"<br><br>💡 Split tickets: <b>£{result['total']}</b> ({legs}), saving £{result['saving']}."
    body = (f"Advance fares for <b>{escape(p['origin'])} → {escape(p['destination'])}</b> on "
            f"<b>{travel.strftime('%a %d %b %Y')}</b> are usually released around now (about "
            f"{p.get('weeks_ahead') or 12} weeks ahead). The cheapest ones go first.{split_html}")
    send_branded(watch.user, f"🚆 Book now: {p['origin']} → {p['destination']}", "Advance fares should be out",
                 body, "#3e63dd", button=("Open National Rail", "https://www.nationalrail.co.uk/"),
                 footer_html="Release dates vary by operator. Check the operator's booking horizon if fares aren't showing yet.")
    watch.last_notified_at = now
    # One more nudge a week later, then stop.
    if not p.get("reminded_again"):
        p["reminded_again"] = True
        watch.params = p
        watch.next_check_at = now + timedelta(days=7)
        watch.message = "Release reminder sent. One more nudge in a week."
    else:
        watch.active = False
        watch.message = "Reminders done."


RUNNERS = {Watch.Kind.RELEASE: run_release, Watch.Kind.FLIGHT: run_flight, Watch.Kind.RAIL: run_rail}


def run_watch(watch, now=None):
    now = now or timezone.now()
    try:
        RUNNERS[watch.kind](watch, now)
    except Exception as exc:
        log.exception("watch %s failed", watch.pk)
        watch.message = f"Check failed ({exc.__class__.__name__}). Will retry."
        watch.next_check_at = now + timedelta(minutes=30)
    watch.last_checked_at = now
    watch.save()
    return watch


def run_due_watches(now=None, limit=50):
    now = now or timezone.now()
    done = 0
    while done < limit:
        with transaction.atomic():
            watch = (Watch.objects.select_for_update(skip_locked=True)
                     .filter(active=True, next_check_at__lte=now).order_by("next_check_at").first())
            if not watch:
                break
            # Claim: push next_check_at forward so another worker skips it while we run.
            Watch.objects.filter(pk=watch.pk).update(next_check_at=now + timedelta(minutes=10))
        run_watch(watch, now)
        done += 1
    return done
