"""Ask for missing profile details one at a time and store the answers.

Deterministic on purpose: it works the same with a tiny local model or none at all.
"""
import re
from datetime import date, datetime

OCCUPATION_WORDS = [
    ("student_employed", ["working student", "student and work", "study and work", "both"]),
    ("self_employed", ["founder", "self-employed", "self employed", "freelance", "own business", "entrepreneur"]),
    ("seeking", ["looking for", "unemployed", "job hunting", "between jobs", "job seeker"]),
    ("student", ["student", "studying", "university", "uni", "college", "school"]),
    ("employed", ["work", "working", "employed", "job", "engineer", "developer", "designer", "manager", "analyst"]),
]


def parse_date(text):
    text = text.strip().replace(",", " ")
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text)
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.strptime(re.sub(r"\s+", " ", text), fmt).date()
        except ValueError:
            continue
    return None


def parse_occupation(text):
    t = text.lower()
    for code, words in OCCUPATION_WORDS:
        if any(re.search(rf"\b{re.escape(w)}\b", t) for w in words):
            return code
    return None


def parse_url(text):
    m = re.search(r"(https?://\S+|(?:www\.)?[\w-]+\.[\w.]+/\S*)", text)
    if not m:
        return None
    url = m.group(1).rstrip(".,)")
    return url if url.startswith("http") else "https://" + url


def parse_int(text, lo, hi):
    m = re.search(r"\d+", text)
    return int(m.group(0)) if m and lo <= int(m.group(0)) <= hi else None


def parse_text(text, limit=200):
    t = text.strip().strip(".").strip()
    t = re.sub(r"^(it'?s|i'?m|my [\w ]{1,20}? is|i study|i work (at|for|as)|i live in|i'?m from|at|in)\s+", "", t, flags=re.I)
    return t[:limit] if t else None


def parse_phone(text):
    digits = re.sub(r"\D", "", text)
    return re.sub(r"[^\d+ ]", "", text).strip() if len(digits) >= 6 else None


def parse_dob(text):
    d = parse_date(text)
    return d if d and date(1900, 1, 1) < d < date.today() else None


def parse_year(text):
    n = parse_int(text, 1, 10)
    return str(n) if n else None


def parse_diet(text):
    if re.fullmatch(r"\s*(no|none|nope|nothing|n/?a)\.?\s*", text, re.I):
        return "None"
    return parse_text(text, 200)


def parse_bio(text):
    t = text.strip()
    return t[:1500] if len(t) > 15 else None


WORKING = ("employed", "self_employed", "student_employed")

# field, question, parser, condition(profile) -> ask?
QUESTIONS = [
    ("first_name", "What's your first name?", lambda t: parse_text(t, 100), None),
    ("last_name", "And your last name?", lambda t: parse_text(t, 100), None),
    ("phone", "What phone number should events use? (Include the country code, like +44…)", parse_phone, None),
    ("date_of_birth", "When were you born? (e.g. 1 May 2003)", parse_dob, None),
    ("city", "Which city are you based in?", lambda t: parse_text(t, 100), None),
    ("country", "Which country?", lambda t: parse_text(t, 100), None),
    ("occupation_status", "Are you a student, working, both, a founder, or looking for work?", parse_occupation, None),
    ("university", "Which university or school do you go to?", lambda t: parse_text(t, 200), lambda p: p.is_student),
    ("field_of_study", "What do you study?", lambda t: parse_text(t, 150), lambda p: p.is_student),
    ("study_year", "Which year of study are you in? (a number is fine)", parse_year, lambda p: p.is_student),
    ("job_title", "What's your job title?", lambda t: parse_text(t, 150), lambda p: p.occupation_status in WORKING),
    ("company", "Which company or organisation?", lambda t: parse_text(t, 150), lambda p: p.occupation_status in WORKING),
    ("linkedin_url", "What's your LinkedIn profile URL?", parse_url, None),
    ("bio", "In two or three sentences, how would you introduce yourself? I'll use it for “tell us about yourself” questions.",
     parse_bio, None),
    ("dietary_restrictions", "Any dietary restrictions? (or say none)", parse_diet, None),
]
SKIP_RE = re.compile(r"^\s*(skip|pass|later|next|don'?t know|idk|prefer not( to say)?|no thanks)\b", re.I)
STOP_RE = re.compile(r"^\s*(stop|enough|that'?s all|i'?m done|cancel|quit)\b", re.I)
LABELS = {f: f.replace("_", " ") for f, *_ in QUESTIONS}
LABELS.update({"linkedin_url": "LinkedIn", "occupation_status": "status", "date_of_birth": "date of birth"})


def next_question(profile, skipped):
    for field, question, _parser, condition in QUESTIONS:
        if field in skipped or getattr(profile, field):
            continue
        if condition and not condition(profile):
            continue
        return field, question
    return None, None


def apply_answer(profile, field, text):
    """Store the parsed answer; returns the saved value or None when it couldn't be understood."""
    parser = next(q[2] for q in QUESTIONS if q[0] == field)
    value = parser(text)
    if value in (None, ""):
        return None
    setattr(profile, field, value)
    profile.save(update_fields=[field, "updated_at"])
    return value
