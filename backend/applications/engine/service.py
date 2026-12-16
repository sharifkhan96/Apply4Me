"""Analyze an event URL into an Application, then submit it."""
import logging
from datetime import datetime, time
from urllib.parse import urlparse

import requests
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime

from accounts.models import SavedAnswer

from . import browser
from .discover import (extract_event, find_registration_form, find_registration_links, is_google_form,
                       parse_google_form)
from .http import get, new_session
from .mapper import map_fields, normalize
from .submit import submit_google_form, submit_html_form
from ..models import Application

log = logging.getLogger(__name__)
MICROSOFT_FORMS_HOSTS = ("forms.office.com", "forms.microsoft.com", "forms.cloud.microsoft", "forms.office365.us")
BROWSER_FIRST_HOSTS = MICROSOFT_FORMS_HOSTS + ("lu.ma", "luma.com", "tally.so", "typeform.com", "partiful.com",
                                               "jotform.com", "airtable.com")


def _host(url):
    return urlparse(url).netloc.lower().removeprefix("www.")


def _matches(host, candidates):
    return any(host == c or host.endswith("." + c) for c in candidates)


def _to_datetime(value):
    if not value:
        return None
    dt = parse_datetime(str(value))
    if dt is None:
        d = parse_date(str(value)[:10])
        dt = datetime.combine(d, time(9, 0)) if d else None
    if dt and timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_default_timezone())
    return dt


def _apply_event(app, event):
    app.event_title = (event.get("title") or app.event_title or "")[:300]
    app.event_start = _to_datetime(event.get("start")) or app.event_start
    app.event_end = _to_datetime(event.get("end")) or app.event_end
    app.event_location = (event.get("location") or app.event_location or "")[:300]
    app.event_image = (event.get("image") or app.event_image or "")[:1000]
    app.event_description = event.get("description") or app.event_description


def _discover(url: str) -> dict:
    """Return {platform, url, form, event, message}."""
    host = _host(url)
    event = {}

    if _matches(host, MICROSOFT_FORMS_HOSTS) or _matches(host, BROWSER_FIRST_HOSTS):
        if browser.available():
            return _discover_with_browser(url, Application.Platform.MICROSOFT_FORMS
                                          if _matches(host, MICROSOFT_FORMS_HOSTS) else Application.Platform.BROWSER)
        if _matches(host, MICROSOFT_FORMS_HOSTS):
            return {"platform": Application.Platform.MICROSOFT_FORMS, "url": url, "form": None, "event": {},
                    "message": "Microsoft Forms needs the browser engine (Playwright) or the autofill bookmarklet."}

    session = new_session()
    try:
        response = get(session, url)
    except requests.RequestException as exc:
        if browser.available():
            return _discover_with_browser(url)
        return {"platform": Application.Platform.UNKNOWN, "url": url, "form": None, "event": {},
                "message": f"Couldn't open the page: {exc.__class__.__name__}."}

    final_url = response.url
    if response.status_code >= 400:
        if browser.available():
            return _discover_with_browser(url)
        return {"platform": Application.Platform.UNKNOWN, "url": final_url, "form": None, "event": {},
                "message": f"The site answered with HTTP {response.status_code}."}

    html = response.text
    if is_google_form(final_url):
        form = parse_google_form(html, final_url)
        if form:
            event = {"title": form.get("title"), "description": form.get("description")}
            message = ""
            if form.get("requires_login") or form.get("has_file_upload"):
                message = "This Google Form needs a Google sign-in. Use the autofill bookmarklet to finish it."
            return {"platform": Application.Platform.GOOGLE_FORMS, "url": final_url, "form": form,
                    "event": event, "message": message,
                    "needs_browser": bool(form.get("requires_login") or form.get("has_file_upload"))}

    event = extract_event(html, final_url)
    form = find_registration_form(html, final_url)
    meaningful = [f for f in (form or {}).get("fields", []) if f["type"] not in ("checkbox",)]
    if form and len(meaningful) >= 2:
        return {"platform": Application.Platform.HTML_FORM, "url": final_url, "form": form, "event": event,
                "message": ""}

    # The event page links to the real form ("Register here" -> Google Form / ticket page).
    for link in find_registration_links(html, final_url):
        if link.rstrip("/") == final_url.rstrip("/"):
            continue
        try:
            inner = _discover_simple(link)
        except requests.RequestException:
            continue
        if inner:
            inner["event"] = {**{k: v for k, v in inner["event"].items() if v}, **{k: v for k, v in event.items() if v}}
            return inner

    if browser.available():
        result = _discover_with_browser(final_url)
        result["event"] = {**event, **{k: v for k, v in result["event"].items() if v}} if event else result["event"]
        return result
    return {"platform": Application.Platform.UNKNOWN, "url": final_url, "form": None, "event": event,
            "message": "No form found in the page's HTML. It is probably built with JavaScript: "
                       "turn on the browser engine or use the autofill bookmarklet."}


def _discover_simple(url):
    response = get(new_session(), url)
    if not response.ok:
        return None
    if is_google_form(response.url):
        form = parse_google_form(response.text, response.url)
        if form:
            return {"platform": Application.Platform.GOOGLE_FORMS, "url": response.url, "form": form,
                    "event": {"title": form.get("title"), "description": form.get("description")}, "message": ""}
    form = find_registration_form(response.text, response.url)
    if form and len([f for f in form["fields"] if f["type"] != "checkbox"]) >= 2:
        return {"platform": Application.Platform.HTML_FORM, "url": response.url, "form": form,
                "event": extract_event(response.text, response.url), "message": ""}
    return None


def _discover_with_browser(url, platform=Application.Platform.BROWSER):
    try:
        result = browser.collect(url)
    except Exception as exc:  # timeouts, blocked by bot protection, crashed browser
        log.warning("browser collect failed for %s: %s", url, exc)
        return {"platform": platform, "url": url, "form": None, "event": {},
                "message": f"The browser couldn't load the form ({exc.__class__.__name__}). "
                           "Try the autofill bookmarklet."}
    event = extract_event(result["html"], result["final_url"])
    fields = [f for f in result["fields"] if f.get("type") != "hidden"]
    if not fields:
        return {"platform": platform, "url": result["final_url"], "form": None, "event": event,
                "message": "Opened the page but found no form. It may need a login or be closed."}
    return {"platform": platform, "url": result["final_url"], "event": event,
            "form": {"action": "", "method": "browser", "hidden": {}, "fields": fields,
                     "revealed": result.get("revealed", False)}, "message": ""}


def _status_for(app):
    if app.platform in (Application.Platform.UNKNOWN,) or not app.fields:
        return Application.Status.NEEDS_BROWSER
    if app.missing_required:
        return Application.Status.NEEDS_INPUT
    return Application.Status.READY


def _user_answers(app) -> dict:
    """Answers the person typed on an earlier preview, by field key and by question text."""
    answers = {}
    for field in app.fields or []:
        if field.get("source") == "you" and field.get("value") not in (None, "", []):
            answers[field["key"]] = field["value"]
            answers["label:" + normalize(field.get("label", ""))] = field["value"]
    return answers


def populate(app: Application) -> dict:
    """Open the page, discover the form and map it with the latest profile.

    Keeps answers the person already gave on a previous look at the same form.
    """
    user = app.user
    profile = user.profile
    previous = _user_answers(app)
    found = _discover(app.url)
    app.url = (found.get("url") or app.url)[:1000]
    app.platform = found["platform"]
    _apply_event(app, found.get("event") or {})
    app.form = {k: v for k, v in (found.get("form") or {}).items() if k != "fields"}
    raw_fields = (found.get("form") or {}).get("fields", [])
    app.fields = map_fields(raw_fields, profile, user.saved_answers.all(), app.event_title)
    for field in app.fields:
        if field["type"] == "file" and field.get("required") and not profile.cv:
            field["missing_cv"] = True
        kept = previous.get(field["key"], previous.get("label:" + normalize(field.get("label", ""))))
        if kept is not None:
            field.update(value=kept, source="you")
    app.message = found.get("message", "")
    app.status = _status_for(app)
    if found.get("needs_browser"):
        app.status = Application.Status.NEEDS_BROWSER
    return found


def analyze(user, url: str, command: str = "", auto_submit: bool | None = None) -> Application:
    app = Application(user=user, url=url[:1000], command=command[:500])
    populate(app)
    app.save()

    should_submit = user.profile.auto_submit if auto_submit is None else auto_submit
    if should_submit and app.status == Application.Status.READY:
        submit(app)
    return app


def schedule(user, url: str, when, command: str = "", notify_email: bool = True) -> Application:
    """Create an application that runs by itself at `when`.

    The form is read once now (best effort), so missing answers can be filled in ahead of time.
    It is read again at run time, because registration forms often only open at that moment.
    """
    app = Application(user=user, url=url[:1000], command=command[:500], scheduled_for=when,
                      notify_email=notify_email)
    try:
        populate(app)
        preview_message = app.message
    except Exception as exc:  # the page may not exist yet; that's fine for a scheduled run
        log.info("schedule preview failed for %s: %s", url, exc)
        preview_message = ""
    app.status = Application.Status.SCHEDULED
    if app.fields and app.missing_required:
        app.message = "Answer the highlighted questions before the scheduled time, or it will stop and email you."
    elif app.fields:
        app.message = "Form checked: everything is filled. It will be submitted automatically."
    else:
        app.message = preview_message or "The form isn't visible yet. It will be checked again at the scheduled time."
    app.save()
    return app


def save_answers(app: Application, overrides: dict, remember: list | None = None) -> Application:
    """Store answers without submitting (used before a scheduled run)."""
    remember = set(remember or [])
    for field in app.fields:
        if field["key"] in overrides:
            field["value"] = overrides[field["key"]]
            field["source"] = "you"
            if field["key"] in remember and field["value"] not in (None, "", []):
                _remember(app.user, field, field["value"])
    if app.status == Application.Status.SCHEDULED:
        app.message = ("Answer the highlighted questions before the scheduled time, or it will stop and email you."
                       if app.missing_required else "All set. It will be submitted automatically.")
    app.save()
    return app


def _remember(user, field, value):
    if field["type"] in ("radio", "select", "checkbox_group"):
        labels = {str(o["value"]): o.get("label") or o["value"] for o in field.get("options", [])}
        values = value if isinstance(value, list) else [value]
        answer = ", ".join(labels.get(str(v), str(v)) for v in values)
    elif field["type"] == "checkbox":
        answer = "yes" if value else "no"
    else:
        answer = str(value)
    question = field.get("label") or field.get("name")
    if not question or not answer:
        return
    existing = next((a for a in user.saved_answers.all() if normalize(a.question) == normalize(question)), None)
    if existing:
        existing.answer = answer
        existing.save(update_fields=["answer"])
    else:
        SavedAnswer.objects.create(user=user, question=question[:500], answer=answer)


def submit(app: Application, overrides: dict | None = None, remember: list | None = None) -> Application:
    overrides = overrides or {}
    remember = set(remember or [])
    user = app.user
    profile = user.profile

    for field in app.fields:
        if field["key"] in overrides:
            field["value"] = overrides[field["key"]]
            field["source"] = "you"
            if field["key"] in remember and field["value"] not in (None, "", []):
                _remember(user, field, field["value"])

    missing = app.missing_required
    if missing:
        app.status = Application.Status.NEEDS_INPUT
        app.message = "Still missing: " + ", ".join(f["label"] or f["name"] for f in missing[:5])
        app.save()
        return app

    values = {f["key"]: f["value"] for f in app.fields if f.get("value") not in (None, "", [])}
    cv_path = profile.cv.path if profile.cv else None

    try:
        if app.platform == Application.Platform.GOOGLE_FORMS:
            result = submit_google_form(app.url, app.fields, values)
        elif app.platform == Application.Platform.HTML_FORM:
            result = submit_html_form(app.url, app.fields, values, cv_path)
        elif app.platform in (Application.Platform.BROWSER, Application.Platform.MICROSOFT_FORMS):
            if not browser.available():
                result = {"ok": False, "message": "The browser engine is off. Use the autofill bookmarklet."}
            else:
                saved = list(user.saved_answers.all())

                def map_more(fields):
                    mapped = map_fields(fields, profile, saved, app.event_title)
                    return {f["key"]: f["value"] for f in mapped if f.get("value") not in (None, "", [])}

                result = browser.submit(app.url, values, cv_path, map_more=map_more,
                                        revealed=app.form.get("revealed", False))
        else:
            result = {"ok": False, "message": "There's no form Apply4Me can submit here."}
    except Exception as exc:
        log.exception("submit failed for application %s", app.pk)
        result = {"ok": False, "message": f"Something went wrong while submitting ({exc.__class__.__name__})."}

    app.submitted_values = {k: v for k, v in values.items()}
    app.response_code = result.get("status")
    app.message = result.get("message", "")
    if result.get("ok"):
        app.status = Application.Status.SUBMITTED
        app.submitted_at = timezone.now()
        used = {f.get("saved_answer_id") for f in app.fields if f.get("source") == "saved"}
        for answer in user.saved_answers.filter(id__in=[u for u in used if u]):
            answer.use_count += 1
            answer.last_used_at = timezone.now()
            answer.save(update_fields=["use_count", "last_used_at"])
    else:
        app.status = Application.Status.FAILED
    app.save()
    return app
