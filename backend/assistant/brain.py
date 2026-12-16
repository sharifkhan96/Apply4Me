"""The Apply4Me assistant.

Reliable parts are deterministic (profile questions, "apply to <link>"), so they work with any
model. Open conversation, explanations and drafting go to the local open-source model.
"""
import json
import logging
import re
from datetime import datetime

import requests
from django.utils import timezone

from applications.engine import service
from applications.engine.command import parse_command
from applications.engine.search import search_event
from travel.models import Watch
from travel.watcher import initial_next_check

from . import llm
from .interview import LABELS, QUESTIONS, SKIP_RE, STOP_RE, apply_answer, next_question
from .models import Conversation

log = logging.getLogger(__name__)
INTERVIEW_RE = re.compile(r"(complete|fill( in| out)?|finish|update|set ?up)\b.*\bprofile|ask me (some |a few )?questions|interview me",
                          re.I)
APPLY_RE = re.compile(r"^\s*(hey[, ]+|hi[, ]+|ok[, ]+)?(apply4me[, ]+)?(can you |could you |please )*"
                      r"(apply|register|sign me up|rsvp|make an application|enrol|enroll)\b", re.I)
APPLIED_RE = re.compile(r"\b(what|which|list|show)\b.*\b(applied|applications?|registered|signed up)\b|my applications", re.I)
SCHEDULED_RE = re.compile(r"\b(what'?s|what is|what are|which|show|list|any)\b.*\b(scheduled|coming up|next|upcoming)\b", re.I)
WATCHES_RE = re.compile(r"\b(what|which|show|list|any|my)\b.*\b(alerts?|watch(es)?|reminders?|deals?)\b", re.I)
SAFE_PROFILE_FIELDS = {"first_name", "last_name", "preferred_name", "city", "country", "university", "field_of_study",
                       "study_year", "degree", "job_title", "company", "industry", "dietary_restrictions",
                       "tshirt_size", "pronouns", "bio", "linkedin_url", "github_url", "website_url"}

TOOLS = [
    {"type": "function", "function": {
        "name": "update_profile",
        "description": "Save a detail the user just told you about themselves to their Apply4Me profile.",
        "parameters": {"type": "object", "properties": {
            "field": {"type": "string", "enum": sorted(SAFE_PROFILE_FIELDS)},
            "value": {"type": "string", "description": "Exactly what the user said."}},
            "required": ["field", "value"]}}},
    {"type": "function", "function": {
        "name": "create_release_alert",
        "description": "Email the user at an exact time, e.g. when registration or ticket sales open.",
        "parameters": {"type": "object", "properties": {
            "title": {"type": "string"}, "at": {"type": "string", "description": "ISO 8601 local time"},
            "url": {"type": "string"}}, "required": ["title", "at"]}}},
]


def _now_iso():
    return timezone.now().isoformat()


def conversation_for(user):
    convo, _ = Conversation.objects.get_or_create(user=user)
    return convo


def _say(convo, content, actions=None):
    msg = {"role": "assistant", "content": content, "at": _now_iso()}
    if actions:
        msg["actions"] = actions
    convo.messages.append(msg)
    return msg


def _context(user):
    p = user.profile
    missing = [LABELS.get(f, f) for f, *_ in QUESTIONS if not getattr(p, f)]
    apps = user.applications.order_by("-created_at")[:6]
    watches = user.watches.filter(active=True)[:6]
    lines = [
        "You are the Apply4Me assistant, a friendly helper inside an app that applies to events for people,",
        "schedules applications for the exact minute registration opens, and watches flight and train deals.",
        f"Today is {timezone.localtime().strftime('%A %d %B %Y, %H:%M')}.",
        "",
        "About the user (from their profile; never invent anything beyond this):",
        f"- Name: {p.full_name or 'unknown'}",
        f"- Status: {p.get_occupation_status_display() if p.occupation_status else 'unknown'}",
        f"- University: {p.university or '-'}; studies: {p.field_of_study or '-'}; year: {p.study_year or '-'}",
        f"- Job: {p.job_title or '-'} at {p.company or '-'}; city: {p.city or '-'}, {p.country or '-'}",
        f"- Bio: {p.bio[:400] or '-'}",
        f"- Profile {p.completeness}% complete. Missing: {', '.join(missing[:8]) or 'nothing important'}.",
        "",
        "Recent applications:" if apps else "No applications yet.",
        *[f"- {a.event_title or a.url} — {a.get_status_display()}"
          + (f", scheduled {timezone.localtime(a.scheduled_for).strftime('%a %d %b %H:%M')}" if a.scheduled_for else "")
          for a in apps],
        "Active travel watches:" if watches else "",
        *[f"- {w.title} ({w.get_kind_display()})" for w in watches],
        "",
        "How to help:",
        "- Keep answers short (under 120 words), warm and practical. Use plain text, no markdown headings.",
        "- To apply, the user can paste an event link here or in the Apply box; for a fixed time, use Schedule.",
        "- To complete their profile, they can say 'ask me questions'.",
        "- Release alerts, flight deal watches and UK train reminders live on the Travel page.",
        "- If you don't know something, say so. Never make up events, prices or links.",
    ]
    return "\n".join(lines)


def _tool_update_profile(user, args, last_user_text):
    field, value = args.get("field"), str(args.get("value") or "").strip()
    if field not in SAFE_PROFILE_FIELDS or not value:
        return None
    if value.lower() not in last_user_text.lower():  # only save what the user actually said
        return None
    setattr(user.profile, field, value[:1500] if field == "bio" else value[:200])
    user.profile.save()
    return f"Saved your {LABELS.get(field, field.replace('_', ' '))}: {value}"


def _tool_release_alert(user, args, last_user_text):
    if not re.search(r"remind|alert|notify|email me|let me know|ping me", last_user_text, re.I):
        return None
    try:
        at = datetime.fromisoformat(str(args.get("at")))
    except ValueError:
        return None
    url = str(args.get("url") or "")
    watch = Watch(user=user, kind=Watch.Kind.RELEASE, title=str(args.get("title") or "Reminder")[:200],
                  url=url if url.startswith("http") else "",
                  params={"repeat": "none", "at": at.isoformat(), "tz": "Europe/London"})
    watch.next_check_at = initial_next_check(watch)
    if not watch.next_check_at:
        return None
    watch.save()
    return f"Alert set: {watch.title}, {timezone.localtime(watch.next_check_at).strftime('%a %d %b, %H:%M')}"


def _llm_reply(user, convo, text):
    history = [{"role": m["role"], "content": m["content"]} for m in convo.messages[-12:]
               if m["role"] in ("user", "assistant")]
    messages = [{"role": "system", "content": _context(user)}, *history]
    done_actions = []
    try:
        for _ in range(2):
            reply = llm.chat(messages, tools=TOOLS)
            calls = reply.get("tool_calls") or []
            if not calls:
                break
            messages.append(reply)
            for call in calls:
                fn = call.get("function", {})
                args = fn.get("arguments") or {}
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except ValueError:
                        args = {}
                handler = {"update_profile": _tool_update_profile, "create_release_alert": _tool_release_alert}.get(fn.get("name"))
                result = handler(user, args, text) if handler else None
                if result:
                    done_actions.append({"type": "note", "text": result})
                messages.append({"role": "tool", "content": result or "Not done: needs the user's explicit words."})
        content = (reply.get("content") or "").strip()
    except llm.LLMUnavailable as exc:
        content = (f"My language model isn't running, so I can only do the basics right now: say "
                   f"“ask me questions” to fill your profile, or paste an event link to apply. ({exc})")
    if not content and done_actions:
        content = "Done ✓"
    return content or "Sorry, I didn't catch that. Could you rephrase?", done_actions


def _ask_next(user, convo, prefix=""):
    field, question = next_question(user.profile, convo.skipped)
    if not field:
        convo.pending_field, convo.interviewing = "", False
        return _say(convo, (prefix + " " if prefix else "") +
                    "Your profile has everything I usually need. 🎉 Paste an event link and I'll apply for you.")
    convo.pending_field, convo.interviewing = field, True
    return _say(convo, (prefix + " " if prefix else "") + question, [{"type": "hint", "text": "Say “skip” to skip, “stop” to finish."}])


def _when(dt):
    return timezone.localtime(dt).strftime("%a %d %b, %H:%M")


def _answer_from_data(user, text):
    """Factual questions are answered from the database, never guessed by the model."""
    if SCHEDULED_RE.search(text) and not APPLIED_RE.search(text.replace("scheduled", "")):
        apps = list(user.applications.filter(status__in=["scheduled", "running"]).order_by("scheduled_for")[:5])
        events = list(user.applications.filter(status="submitted", event_start__gte=timezone.now()).order_by("event_start")[:5])
        if not apps and not events:
            return "Nothing scheduled yet. Pick “Schedule” next to the Apply box to apply at an exact time.", []
        lines = [f"• Applying to {a.event_title or a.url} on {_when(a.scheduled_for)}" for a in apps]
        lines += [f"• Attending {a.event_title} on {_when(a.event_start)}" for a in events]
        return "Here's what's coming up:\n" + "\n".join(lines), [
            {"type": "application", "id": a.pk, "title": a.event_title or a.url, "status": a.status} for a in apps + events][:4]
    if APPLIED_RE.search(text):
        apps = list(user.applications.exclude(status="cancelled").order_by("-created_at")[:6])
        if not apps:
            return "You haven't applied to anything yet. Paste an event link here and I'll start.", []
        submitted = sum(1 for a in apps if a.status == "submitted")
        return (f"Your latest {len(apps)} application{'s' if len(apps) > 1 else ''} ({submitted} submitted):"), [
            {"type": "application", "id": a.pk, "title": a.event_title or a.url, "status": a.status} for a in apps]
    if WATCHES_RE.search(text):
        watches = list(user.watches.filter(active=True)[:6])
        if not watches:
            return "No alerts or deal watches yet. Create one on the Travel page.", []
        lines = [f"• {w.title} ({w.get_kind_display().lower()})" + (f", next {_when(w.next_check_at)}" if w.next_check_at else "")
                 + (f", best {w.currency} {w.best_price}" if w.best_price else "") for w in watches]
        return "Your active alerts and watches:\n" + "\n".join(lines), []
    return None


def handle(user, text: str) -> list[dict]:
    """Process one user message; returns the new assistant messages."""
    convo = conversation_for(user)
    text = (text or "").strip()[:2000]
    convo.messages.append({"role": "user", "content": text, "at": _now_iso()})
    start = len(convo.messages)

    if convo.pending_field and convo.interviewing:
        if STOP_RE.search(text):
            convo.pending_field, convo.interviewing = "", False
            _say(convo, f"No problem. Your profile is {user.profile.completeness}% complete. Ask me anything, or paste an event link.")
        elif SKIP_RE.search(text):
            convo.skipped = list({*convo.skipped, convo.pending_field})
            _ask_next(user, convo, "Skipped.")
        else:
            field = convo.pending_field
            saved = apply_answer(user.profile, field, text)
            if saved is not None:
                shown = user.profile.get_occupation_status_display() if field == "occupation_status" else saved
                _ask_next(user, convo, f"Got it: {shown} ✓.")
            elif text.endswith("?"):
                content, actions = _llm_reply(user, convo, text)
                _say(convo, content + "\n\n(Back to my question whenever you're ready, or say “skip”.)", actions)
            else:
                _say(convo, "Hmm, I couldn't read that one. Could you say it another way? Or say “skip”.")
    elif INTERVIEW_RE.search(text):
        convo.skipped = []
        _ask_next(user, convo, "Sure, a few quick questions. I'll save each answer straight to your profile.")
    else:
        parsed = parse_command(text)
        if parsed.url and (APPLY_RE.search(text) or len(text) - len(parsed.url) < 15):
            app = service.analyze(user, parsed.url, command=text)
            status = app.get_status_display().lower()
            _say(convo, f"On it. I opened {app.event_title or parsed.url}: {status}." +
                 (" You're in! 🎉" if app.status == "submitted" else
                  " Have a quick look and press Apply." if app.status in ("ready", "needs_input") else ""),
                 [{"type": "application", "id": app.pk, "title": app.event_title or parsed.url, "status": app.status}])
        elif APPLY_RE.search(text) and parsed.query:
            try:
                candidates = search_event(parsed.query)[:4]
            except requests.RequestException:
                candidates = []
            if candidates:
                _say(convo, f"I found these for “{parsed.query}”. Which one should I apply to?",
                     [{"type": "candidate", "url": c["url"], "title": c["title"]} for c in candidates])
            else:
                _say(convo, f"I couldn't search for “{parsed.query}” right now. Paste the event link and I'll handle the rest.")
        elif (factual := _answer_from_data(user, text)) is not None:
            _say(convo, *factual)
        else:
            content, actions = _llm_reply(user, convo, text)
            _say(convo, content, actions)

    convo.messages = convo.messages[-200:]
    convo.save()
    return convo.messages[start:] if start <= len(convo.messages) else convo.messages[-1:]


def draft_answer(user, question: str, event_title: str = "", max_words: int = 120) -> str:
    """Write a first-person answer to a form question from the user's own profile."""
    p = user.profile
    facts = [f"Name: {p.full_name}" if p.full_name else "",
             f"Status: {p.get_occupation_status_display()}" if p.occupation_status else "",
             f"Studies {p.field_of_study} at {p.university}, year {p.study_year}" if p.university else "",
             f"Works as {p.job_title} at {p.company}" if p.company else "",
             f"Based in {p.city}" if p.city else "", f"Bio: {p.bio}" if p.bio else ""]
    prompt = [
        {"role": "system", "content": "You write short, genuine answers for event registration forms in the first person. "
                                      "Use ONLY the facts given. Never invent achievements, numbers or experiences. "
                                      f"Maximum {max_words} words. No greeting, no sign-off, no quotation marks."},
        {"role": "user", "content": "Facts about me:\n" + "\n".join(f for f in facts if f) +
                                    f"\n\nEvent: {event_title or 'this event'}\nQuestion: {question}\n\nMy answer:"},
    ]
    reply = llm.chat(prompt, temperature=0.6, max_tokens=max_words * 2)
    text = (reply.get("content") or "").strip()
    # Small models like to add "Sure! Here's my answer:" before the answer itself.
    lines = text.splitlines()
    while len(lines) > 1 and (lines[0].rstrip().endswith(":") or re.match(r"^(sure|of course|certainly|i'?m glad|here'?s)\b", lines[0], re.I)):
        lines = lines[1:]
    text = "\n".join(lines).strip()
    text = re.sub(r"^(sure|of course|certainly)[!,.]\s*", "", text, flags=re.I)
    return text.strip().strip('"')
