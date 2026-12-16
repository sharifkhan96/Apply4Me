"""Run scheduled applications when they're due.

Safe to run in several processes: each run is claimed with SELECT ... FOR UPDATE SKIP LOCKED.
"""
import logging
from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from ..models import Application
from ..notifications import notify
from . import service

log = logging.getLogger(__name__)
RETRY_EVERY = timedelta(minutes=5)
RETRY_WINDOW = timedelta(hours=1)  # keep trying this long when the form isn't open yet
STALE_RUN = timedelta(minutes=15)  # a "running" job older than this crashed; run it again


def _claim(now):
    with transaction.atomic():
        app = (
            Application.objects.select_for_update(skip_locked=True)
            .filter(status=Application.Status.SCHEDULED, scheduled_for__lte=now)
            .filter(Q(last_attempt_at__isnull=True) | Q(last_attempt_at__lte=now - RETRY_EVERY))
            .order_by("scheduled_for")
            .first()
        )
        if not app:
            return None
        app.status = Application.Status.RUNNING
        app.attempts += 1
        app.last_attempt_at = now
        app.save(update_fields=["status", "attempts", "last_attempt_at", "updated_at"])
        return app


def _retry_or(app, now, final_status, message):
    if now < app.scheduled_for + RETRY_WINDOW:
        app.status = Application.Status.SCHEDULED
        app.message = f"{message} Trying again in a few minutes (attempt {app.attempts})."
        app.save()
        return False
    app.status = final_status
    app.message = message
    app.save()
    return True


def run_one(app, now=None):
    now = now or timezone.now()
    try:
        service.populate(app)
    except Exception as exc:
        log.exception("scheduled populate failed for %s", app.pk)
        if _retry_or(app, now, Application.Status.FAILED, f"Couldn't open the event page ({exc.__class__.__name__})."):
            notify(app)
        return app

    if not app.fields:
        # Registration probably isn't open yet.
        if _retry_or(app, now, app.status, app.message or "No registration form on the page yet."):
            notify(app)
        return app

    if app.status == Application.Status.READY:
        service.submit(app)
    else:
        app.save()
    notify(app)
    return app


def run_due(now=None, limit=20):
    """Run every due application. Returns how many were processed."""
    now = now or timezone.now()
    Application.objects.filter(status=Application.Status.RUNNING, last_attempt_at__lt=now - STALE_RUN) \
        .update(status=Application.Status.SCHEDULED)
    done = 0
    while done < limit:
        app = _claim(now)
        if not app:
            break
        log.info("running scheduled application %s (%s)", app.pk, app.url)
        run_one(app, now)
        done += 1
    return done
