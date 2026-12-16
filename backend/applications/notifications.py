"""Emails sent after a scheduled application runs."""
import logging
from html import escape

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from .models import Application

log = logging.getLogger(__name__)

COPY = {
    Application.Status.SUBMITTED: ("You're in: {title}", "Apply4Me applied for you",
                                   "Your application to <b>{title}</b> was submitted at {when}.", "#1f9d6b"),
    Application.Status.NEEDS_INPUT: ("One answer needed: {title}", "Apply4Me needs one answer",
                                     "The form for <b>{title}</b> asks something your profile doesn't cover yet. "
                                     "Answer it and Apply4Me will send it right away.", "#c27c0e"),
    Application.Status.NEEDS_BROWSER: ("Finish in your browser: {title}", "This one needs you in the browser",
                                       "<b>{title}</b> needs a login or a check Apply4Me can't do for you. "
                                       "Open it and click your Apply4Me bookmarklet to fill it in seconds.", "#3e63dd"),
    Application.Status.FAILED: ("Couldn't apply: {title}", "The application didn't go through",
                                "Apply4Me tried to apply to <b>{title}</b> but it didn't work.", "#d93f4c"),
}


def _html(app, heading, body, color, link):
    missing = "".join(f"<li>{escape(f.get('label') or f.get('name') or '')}</li>" for f in app.missing_required[:6])
    missing_block = f'<ul style="margin:12px 0 0;padding-left:18px;color:#4a4852">{missing}</ul>' if missing else ""
    detail = f'<p style="margin:14px 0 0;color:#8b8993;font-size:14px">{escape(app.message)}</p>' if app.message else ""
    return f"""<!doctype html><html><body style="margin:0;background:#faf8f5;font-family:Inter,-apple-system,Segoe UI,sans-serif">
<div style="max-width:520px;margin:0 auto;padding:32px 20px">
  <div style="font-weight:700;font-size:17px;letter-spacing:-.02em;margin-bottom:18px">Apply4Me</div>
  <div style="background:#fff;border:1px solid rgba(0,0,0,.07);border-radius:20px;overflow:hidden">
    <div style="height:6px;background:{color}"></div>
    <div style="padding:26px">
      <div style="font-family:Georgia,serif;font-size:28px;line-height:1.15;color:#16151a">{escape(heading)}</div>
      <p style="margin:12px 0 0;color:#4a4852;font-size:15px;line-height:1.55">{body}</p>{missing_block}{detail}
      <a href="{link}" style="display:inline-block;margin-top:22px;background:#16151a;color:#fff;text-decoration:none;
         padding:12px 22px;border-radius:99px;font-weight:600;font-size:14px">Open in Apply4Me</a>
    </div>
  </div>
  <p style="color:#8b8993;font-size:12px;margin-top:18px">You scheduled this application in Apply4Me.
  Event page: <a href="{escape(app.url)}" style="color:#7c5cff">{escape(app.url[:80])}</a></p>
</div></body></html>"""


def notify(app: Application) -> bool:
    copy = COPY.get(app.status)
    if not copy or not app.notify_email or app.notified_at:
        return False
    recipient = app.user.profile.email or app.user.email
    if not recipient:
        return False
    title = app.event_title or app.url
    subject_t, heading, body_t, color = copy
    when = timezone.localtime(app.submitted_at or timezone.now()).strftime("%a %d %b, %H:%M")
    body = body_t.format(title=escape(title), when=when)
    link = f"{settings.FRONTEND_URL.rstrip('/')}/applications/{app.pk}"
    text = f"{heading}\n\n{body_t.format(title=title, when=when).replace('<b>', '').replace('</b>', '')}\n\n" \
           f"{app.message}\n\nOpen: {link}\nEvent: {app.url}"
    try:
        send_mail(subject_t.format(title=title)[:150], text, settings.DEFAULT_FROM_EMAIL, [recipient],
                  html_message=_html(app, heading, body, color, link))
    except Exception:
        log.exception("could not email user %s about application %s", app.user_id, app.pk)
        return False
    app.notified_at = timezone.now()
    app.save(update_fields=["notified_at"])
    return True


def send_branded(user, subject, heading, body_html, color="#7c5cff", button=None, footer_html="", text=""):
    """Send an email in the Apply4Me style. button = (label, url). Returns True when sent."""
    recipient = getattr(getattr(user, "profile", None), "email", "") or user.email
    if not recipient:
        return False
    button_html = (f'<a href="{escape(button[1])}" style="display:inline-block;margin-top:22px;background:#16151a;'
                   f'color:#fff;text-decoration:none;padding:12px 22px;border-radius:99px;font-weight:600;'
                   f'font-size:14px">{escape(button[0])}</a>') if button else ""
    html = f"""<!doctype html><html><body style="margin:0;background:#faf8f5;font-family:Inter,-apple-system,Segoe UI,sans-serif">
<div style="max-width:520px;margin:0 auto;padding:32px 20px">
  <div style="font-weight:700;font-size:17px;letter-spacing:-.02em;margin-bottom:18px">Apply4Me</div>
  <div style="background:#fff;border:1px solid rgba(0,0,0,.07);border-radius:20px;overflow:hidden">
    <div style="height:6px;background:{color}"></div>
    <div style="padding:26px">
      <div style="font-family:Georgia,serif;font-size:28px;line-height:1.15;color:#16151a">{escape(heading)}</div>
      <div style="margin:12px 0 0;color:#4a4852;font-size:15px;line-height:1.55">{body_html}</div>{button_html}
    </div>
  </div>
  <p style="color:#8b8993;font-size:12px;margin-top:18px">{footer_html}</p>
</div></body></html>"""
    try:
        send_mail(subject[:150], text or heading, settings.DEFAULT_FROM_EMAIL, [recipient], html_message=html)
    except Exception:
        log.exception("could not email user %s", user.pk)
        return False
    return True
