import json
from datetime import timedelta
from pathlib import Path

import requests
from django.conf import settings
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action, api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from accounts.models import Profile

from .engine import browser
from .engine import service
from .engine.command import parse_command
from .engine.mapper import map_fields
from .engine.search import search_event
from .ics import build_calendar
from .models import Application
from .serializers import ApplicationListSerializer, ApplicationSerializer

ASSETS = Path(__file__).resolve().parent / "assets"


def _previous(user, url, exclude_pk=None):
    return (user.applications.filter(url=url, status=Application.Status.SUBMITTED).exclude(pk=exclude_pk)
            .order_by("-submitted_at").first())


def _parse_when(raw):
    """Validate a requested schedule time. Returns (datetime | None, error | None)."""
    if not raw:
        return None, None
    when = parse_datetime(str(raw))
    if when is None:
        return None, "Couldn't read that date and time."
    if timezone.is_naive(when):
        when = timezone.make_aware(when)
    if when < timezone.now() - timedelta(minutes=1):
        return None, "That time is in the past."
    if when > timezone.now() + timedelta(days=366):
        return None, "Pick a time within the next year."
    return when, None


def _analyze_response(request, url, command="", auto_submit=None):
    when, error = _parse_when(request.data.get("scheduled_for"))
    if error:
        return Response({"detail": error}, status=400)
    if when:
        app = service.schedule(request.user, url, when, command=command,
                               notify_email=request.data.get("notify_email", True) is not False)
        return Response({"kind": "application", "application": ApplicationSerializer(app).data},
                        status=status.HTTP_201_CREATED)
    app = service.analyze(request.user, url, command=command, auto_submit=auto_submit)
    previous = _previous(request.user, app.url, exclude_pk=app.pk)
    data = {"kind": "application", "application": ApplicationSerializer(app).data}
    if previous:
        data["already_applied"] = {"id": previous.pk, "submitted_at": previous.submitted_at}
    return Response(data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
def apply_command(request):
    """One box for everything: a URL, a domain, or "apply for me to XYZ"."""
    command = (request.data.get("command") or "").strip()
    auto_submit = request.data.get("auto_submit")
    parsed = parse_command(command)
    if parsed.kind == "empty":
        return Response({"detail": "Tell me which event: paste a link or say its name."}, status=400)
    if parsed.kind == "url":
        return _analyze_response(request, parsed.url, command, auto_submit)
    try:
        candidates = search_event(parsed.query)
    except requests.RequestException:
        return Response({"kind": "candidates", "query": parsed.query, "candidates": [],
                         "detail": "Web search is unavailable right now. Paste the event link instead."})
    return Response({"kind": "candidates", "query": parsed.query, "candidates": candidates})


class ApplicationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                         mixins.DestroyModelMixin, viewsets.GenericViewSet):
    def get_queryset(self):
        qs = self.request.user.applications.all()
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status=status_filter)
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(event_title__icontains=q) | Q(url__icontains=q) | Q(event_location__icontains=q))
        return qs

    def get_serializer_class(self):
        return ApplicationListSerializer if self.action == "list" else ApplicationSerializer

    @action(detail=False, methods=["post"])
    def analyze(self, request):
        url = (request.data.get("url") or "").strip()
        parsed = parse_command(url)
        if not parsed.url:
            return Response({"detail": "That doesn't look like a link."}, status=400)
        return _analyze_response(request, parsed.url, request.data.get("command", ""),
                                 request.data.get("auto_submit"))

    @action(detail=False, methods=["post"])
    def batch(self, request):
        targets = [t for t in (request.data.get("targets") or []) if str(t).strip()][:10]
        results = []
        for target in targets:
            parsed = parse_command(str(target))
            if not parsed.url:
                results.append({"target": target, "error": "Not a link."})
                continue
            try:
                when, error = _parse_when(request.data.get("scheduled_for"))
                if error:
                    return Response({"detail": error}, status=400)
                app = (service.schedule(request.user, parsed.url, when, command=str(target)) if when else
                       service.analyze(request.user, parsed.url, command=str(target),
                                       auto_submit=request.data.get("auto_submit")))
                results.append({"target": target, "application": ApplicationListSerializer(app).data})
            except Exception as exc:  # one bad site shouldn't stop the batch
                results.append({"target": target, "error": f"Failed ({exc.__class__.__name__})."})
        return Response({"results": results})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        app = self.get_object()
        if app.status == Application.Status.RUNNING:
            return Response({"detail": "Apply4Me is applying right now. Give it a minute."}, status=409)
        if app.status == Application.Status.SUBMITTED and not request.data.get("force"):
            return Response({"detail": "Already submitted. Send force=true to submit again."}, status=409)
        overrides = request.data.get("values") or {}
        remember = request.data.get("remember") or []
        app = service.submit(app, overrides=overrides, remember=remember)
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["post"])
    def prepare(self, request, pk=None):
        """Save answers ahead of a scheduled run without submitting."""
        app = service.save_answers(self.get_object(), request.data.get("values") or {}, request.data.get("remember"))
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["post"])
    def reschedule(self, request, pk=None):
        app = self.get_object()
        if app.status not in (Application.Status.SCHEDULED, Application.Status.CANCELLED,
                              Application.Status.NEEDS_INPUT, Application.Status.FAILED,
                              Application.Status.NEEDS_BROWSER, Application.Status.READY):
            return Response({"detail": "This application can't be rescheduled."}, status=409)
        when, error = _parse_when(request.data.get("scheduled_for"))
        if error or not when:
            return Response({"detail": error or "Pick a date and time."}, status=400)
        app.scheduled_for = when
        app.status = Application.Status.SCHEDULED
        app.attempts = 0
        app.last_attempt_at = None
        app.notified_at = None
        if "notify_email" in request.data:
            app.notify_email = bool(request.data["notify_email"])
        app.message = "Scheduled. It will be submitted automatically."
        app.save()
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        app = self.get_object()
        if app.status != Application.Status.SCHEDULED:
            return Response({"detail": "Only scheduled applications can be cancelled."}, status=409)
        app.status = Application.Status.CANCELLED
        app.message = "Cancelled. Nothing was sent."
        app.save()
        return Response(ApplicationSerializer(app).data)

    @action(detail=True, methods=["post"])
    def refresh(self, request, pk=None):
        """Re-read the page and re-map with the latest profile and saved answers."""
        old = self.get_object()
        return _analyze_response(request, old.url, old.command, auto_submit=False)

    @action(detail=True, methods=["get"])
    def ics(self, request, pk=None):
        app = self.get_object()
        response = HttpResponse(build_calendar([app], app.event_title), content_type="text/calendar")
        response["Content-Disposition"] = f'attachment; filename="apply4me-{app.pk}.ics"'
        return response

    @action(detail=False, methods=["get"])
    def calendar(self, request):
        apps = request.user.applications.filter(status=Application.Status.SUBMITTED, event_start__isnull=False)
        response = HttpResponse(build_calendar(apps), content_type="text/calendar")
        response["Content-Disposition"] = 'attachment; filename="apply4me-events.ics"'
        return response


@api_view(["GET"])
def stats(request):
    apps = request.user.applications.all()
    counts = dict(apps.values_list("status").annotate(n=Count("id")))
    submitted = apps.filter(status=Application.Status.SUBMITTED)
    autofilled = sum(sum(1 for f in a.fields if f.get("source") in ("profile", "saved"))
                     for a in submitted.only("fields"))
    now = timezone.now()
    upcoming = submitted.filter(event_start__gte=now).order_by("event_start")[:5]
    return Response({
        "total": apps.count(),
        "submitted": counts.get(Application.Status.SUBMITTED, 0),
        "needs_attention": sum(counts.get(s, 0) for s in (Application.Status.NEEDS_INPUT, Application.Status.READY,
                                                           Application.Status.FAILED, Application.Status.NEEDS_BROWSER)),
        "scheduled": ApplicationListSerializer(
            apps.filter(status__in=[Application.Status.SCHEDULED, Application.Status.RUNNING]).order_by("scheduled_for")[:8],
            many=True).data,
        "this_month": submitted.filter(submitted_at__gte=now - timedelta(days=30)).count(),
        "fields_autofilled": autofilled,
        # ~8 seconds per field typed by hand, plus ~1 minute finding and opening the form.
        "minutes_saved": round((autofilled * 8 + submitted.count() * 60) / 60),
        "upcoming": ApplicationListSerializer(upcoming, many=True).data,
        "profile_completeness": request.user.profile.completeness,
        "saved_answers": request.user.saved_answers.count(),
        "browser_engine": browser.available(),
    })


# --------------------------------------------------------------------------- autofill bookmarklet
def _profile_for_key(request):
    key = request.headers.get("X-Autofill-Key") or request.GET.get("k") or ""
    if len(key) < 20:
        return None
    return Profile.objects.select_related("user").filter(autofill_key=key).first()


@api_view(["POST"])
@authentication_classes([])
@permission_classes([permissions.AllowAny])
def autofill_map(request):
    profile = _profile_for_key(request)
    if not profile:
        return Response({"detail": "Invalid autofill key. Copy a fresh bookmarklet from Apply4Me settings."},
                        status=403)
    fields = request.data.get("fields") or []
    if not isinstance(fields, list) or len(fields) > 300:
        return Response({"detail": "Bad field list."}, status=400)
    page_url = (request.data.get("url") or "")[:1000]
    title = (request.data.get("title") or "")[:300]
    user = profile.user
    mapped = map_fields(fields, profile, user.saved_answers.all(), title)
    values = {f["key"]: f["value"] for f in mapped if f.get("value") not in (None, "", []) and f["type"] != "file"}

    if page_url.startswith("http"):
        app = user.applications.filter(url=page_url, platform=Application.Platform.BOOKMARKLET).first() \
            or Application(user=user, url=page_url, platform=Application.Platform.BOOKMARKLET)
        app.event_title = title or app.event_title
        app.fields = mapped
        app.status = Application.Status.AUTOFILLED
        app.message = "Filled in your browser. Review the page and press its submit button."
        app.save()

    return Response({
        "values": values,
        "missing": [{"key": f["key"], "label": f["label"]} for f in mapped
                    if f.get("required") and f.get("value") in (None, "", []) and f["type"] != "file"],
        "files": [f["key"] for f in mapped if f["type"] == "file"],
        "name": profile.first_name,
    })


@api_view(["GET"])
@authentication_classes([])
@permission_classes([permissions.AllowAny])
def bookmarklet_js(request):
    profile = _profile_for_key(request)
    if not profile:
        return HttpResponse("alert('Apply4Me: this bookmarklet is no longer valid. Get a new one in Settings.');",
                            content_type="application/javascript", status=200)
    collector = (ASSETS / "collector.js").read_text()
    runner = (ASSETS / "bookmarklet.js").read_text()
    config = json.dumps({"api": settings.PUBLIC_BASE_URL.rstrip("/"), "key": profile.autofill_key})
    body = f"{collector}\n;(function(CONFIG){{{runner}}})({config});"
    response = HttpResponse(body, content_type="application/javascript")
    response["Cache-Control"] = "no-store"
    return response
