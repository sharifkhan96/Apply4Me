"""Match form questions to profile data and saved answers."""
import re
from difflib import SequenceMatcher

# (profile key, patterns). Earlier rules win, so specific ones come first.
RULES: list[tuple[str, list[str]]] = [
    # Travel documents first: "passport expiry date" must not become date of birth, "frequent flyer number" not phone.
    ("passport_expiry", [r"passport.*(expir|valid until|expiry)", r"(expir|expiry) date", r"date of expir", r"valid until"]),
    ("passport_country", [r"(issuing|issued by|passport) (country|nation|authority)", r"country of issue", r"issuing state"]),
    ("passport_number", [r"passport", r"document number", r"travel document", r"\bid (card )?number\b"]),
    ("frequent_flyer", [r"frequent fl", r"loyalty", r"mileage", r"airline membership", r"executive club", r"miles ?(and|&) ?more", r"flying blue"]),
    ("railcard_number", [r"railcard (number|no)", r"discount card number"]),
    ("railcard", [r"railcard", r"discount card"]),
    ("seat_preference", [r"seat pref", r"seating pref", r"window or aisle"]),
    ("cv", [r"\bcv\b", r"resume", r"résumé", r"curriculum"]),
    ("email", [r"e-?mail", r"\bmail\b"]),
    ("emergency_contact_phone", [r"emergency.*(phone|number|mobile)"]),
    ("emergency_contact_name", [r"emergency contact", r"emergency.*name", r"next of kin"]),
    ("linkedin_url", [r"linked ?in"]),
    ("github_url", [r"git ?hub"]),
    ("twitter_handle", [r"twitter", r"\bx handle\b", r"\bx\.com\b"]),
    ("website_url", [r"website", r"portfolio", r"personal (site|page|url)", r"\bblog\b"]),
    ("preferred_name", [r"preferred name", r"nick ?name", r"what should we call you", r"badge name", r"name on (your )?badge"]),
    ("first_name", [r"first ?name", r"given ?name", r"forename", r"\bfname\b", r"vorname", r"prénom"]),
    ("last_name", [r"last ?name", r"surname", r"family ?name", r"\blname\b", r"nachname"]),
    ("middle_name", [r"middle ?name"]),
    ("date_of_birth", [r"date of birth", r"birth ?date", r"birthday", r"\bdob\b", r"born on", r"geburtsdatum"]),
    ("age", [r"^age\b", r"\bhow old\b", r"your age", r"\bage\b"]),
    ("phone", [r"phone", r"mobile", r"cell", r"\btel\b", r"telephone", r"whatsapp", r"contact number"]),
    ("pronouns", [r"pronoun"]),
    ("gender", [r"gender", r"\bsex\b"]),
    ("nationality", [r"nationality", r"citizenship"]),
    ("postal_code", [r"postal", r"\bzip\b", r"post ?code", r"\bplz\b"]),
    ("country", [r"country", r"\bland\b"]),
    ("city", [r"\bcity\b", r"town", r"based in", r"where (are you|do you) (live|based|from)", r"location"]),
    ("address", [r"address", r"street"]),
    ("graduation_year", [r"graduat", r"\bgrad year\b", r"year of completion", r"expected (to )?finish"]),
    ("study_year", [r"year of study", r"study year", r"which year", r"current year", r"academic year", r"year in (school|university|college)", r"semester", r"level of study"]),
    ("student_id", [r"student (id|number)", r"matriculation", r"matrikel"]),
    ("university", [r"universit", r"school", r"college", r"institution", r"institute", r"\bcampus\b", r"hochschule"]),
    ("degree", [r"degree", r"bachelor|master|phd", r"level of education", r"education level", r"qualification"]),
    ("field_of_study", [r"field of study", r"\bmajor\b", r"course of study", r"study program", r"programme", r"what do you study", r"subject", r"discipline", r"studiengang"]),
    ("occupation_status", [r"occupation", r"employment status", r"current status", r"are you (a )?(student|working|employed)", r"student or", r"professional status", r"what best describes you", r"i am a"]),
    ("job_title", [r"job ?title", r"position", r"\brole\b", r"designation", r"what do you do"]),
    ("company", [r"company", r"employer", r"organi[sz]ation", r"\borg\b", r"workplace", r"where do you work", r"affiliation", r"startup name"]),
    ("industry", [r"industry", r"sector"]),
    ("title", [r"^title$", r"salutation", r"^(mr|ms)\b", r"honorific", r"^title\b"]),
    ("years_experience", [r"years of (work )?experience", r"experience \(years\)", r"how many years"]),
    ("dietary_restrictions", [r"diet", r"food", r"allerg", r"vegetarian|vegan", r"meal"]),
    ("tshirt_size", [r"t-? ?shirt", r"shirt size", r"\bsize\b", r"hoodie"]),
    ("accessibility_needs", [r"accessib", r"disabilit", r"special (needs|requirements)", r"accommodation"]),
    ("bio", [r"\bbio\b", r"about (yourself|you)", r"introduce yourself", r"tell us (a bit |a little )?about", r"short description of you"]),
    ("full_name", [r"full ?name", r"your name", r"^name$", r"^name\b", r"\bname\b", r"\bnom\b"]),
]

TYPE_HINTS = {"email": "email", "tel": "phone", "file": "cv"}

OCCUPATION_SYNONYMS = {
    "student": ["student", "studying", "university", "undergraduate", "graduate student", "pupil", "studierend"],
    "employed": ["employed", "working", "professional", "full-time", "full time", "employee", "industry", "working professional"],
    "self_employed": ["self-employed", "self employed", "founder", "entrepreneur", "freelance", "business owner"],
    "student_employed": ["student", "working student", "part-time"],
    "seeking": ["unemployed", "looking for", "job seeker", "seeking", "between jobs", "open to work"],
    "other": ["other"],
}

CONSENT_PATTERNS = [r"\bagree\b", r"terms", r"privacy", r"consent", r"code of conduct", r"gdpr", r"i accept", r"policy"]


def normalize(text: str) -> str:
    text = (text or "").lower()
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = re.sub(r"[_\-\[\].]+", " ", text)
    text = re.sub(r"[^\w\s@/?]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def field_text(field: dict) -> str:
    parts = [field.get("label", ""), field.get("placeholder", "")]
    if not re.match(r"^entry\.\d+$", field.get("name", "")):
        parts += [field.get("name", ""), field.get("html_id", "")]
    return normalize(" ".join(p for p in parts if p))


def guess_profile_key(field: dict) -> tuple[str | None, float]:
    label = normalize(field.get("label", ""))
    text = field_text(field)
    for key, patterns in RULES:
        for pattern in patterns:
            if label and re.search(pattern, label):
                return key, 0.95
    for key, patterns in RULES:
        for pattern in patterns:
            if re.search(pattern, text):
                return key, 0.8
    hinted = TYPE_HINTS.get(field.get("type"))
    if hinted:
        return hinted, 0.7
    return None, 0.0


def similarity(a: str, b: str) -> float:
    a, b = normalize(a), normalize(b)
    if not a or not b:
        return 0.0
    ratio = SequenceMatcher(None, a, b).ratio()
    ta, tb = set(a.split()), set(b.split())
    jaccard = len(ta & tb) / len(ta | tb) if ta | tb else 0
    return max(ratio, jaccard)


def best_option(options: list[dict], wanted, synonyms: list[str] | None = None) -> str | None:
    """Pick the option whose label best matches `wanted` (and its synonyms)."""
    if not options or wanted in (None, ""):
        return None
    targets = [str(wanted)] + (synonyms or [])
    best, best_score = None, 0.0
    for option in options:
        label = normalize(option.get("label") or option.get("value"))
        if not label or label in {"select", "choose", "please select", "select an option", "choose an option"}:
            continue
        for target in targets:
            t = normalize(target)
            if not t:
                continue
            if label == t:
                score = 1.0
            elif t in label or label in t:
                score = 0.85
            else:
                score = similarity(label, t)
            if score > best_score:
                best, best_score = option.get("value"), score
    return best if best_score >= 0.6 else None


def profile_values(profile) -> dict:
    """Flatten a Profile into the keys used by RULES."""
    if profile is None:
        return {}
    values = {
        key: getattr(profile, key, "") for key in [
            "first_name", "middle_name", "last_name", "preferred_name", "email", "phone", "gender", "pronouns",
            "nationality", "address", "city", "postal_code", "country", "job_title", "company", "industry",
            "university", "degree", "field_of_study", "study_year", "student_id", "linkedin_url", "github_url",
            "website_url", "twitter_handle", "bio", "dietary_restrictions", "tshirt_size", "accessibility_needs",
            "emergency_contact_name", "emergency_contact_phone", "title", "passport_number",
            "passport_country", "frequent_flyer", "railcard", "railcard_number", "seat_preference",
        ]
    }
    values["full_name"] = profile.full_name
    values["preferred_name"] = profile.preferred_name or profile.first_name
    values["date_of_birth"] = profile.date_of_birth.isoformat() if profile.date_of_birth else ""
    expiry = getattr(profile, "passport_expiry", None)
    values["passport_expiry"] = expiry.isoformat() if expiry else ""
    values["age"] = str(profile.age) if profile.age is not None else ""
    values["graduation_year"] = str(profile.graduation_year or "")
    values["years_experience"] = "" if profile.years_experience is None else str(profile.years_experience)
    values["occupation_status"] = profile.get_occupation_status_display() if profile.occupation_status else ""
    values["_occupation_code"] = profile.occupation_status
    values["cv"] = profile.cv.name.rsplit("/", 1)[-1] if profile.cv else ""
    if profile.is_student and not values["company"]:
        values["company"] = profile.university  # "Organization" on student applications
    return {k: ("" if v is None else v) for k, v in values.items()}


class TemplateValues(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def render_template(answer: str, context: dict) -> str:
    try:
        return answer.format_map(TemplateValues(context))
    except (ValueError, IndexError):
        return answer


def _coerce(field: dict, value, key: str | None, values: dict):
    """Adapt a raw profile value to the field's input type and options."""
    kind = field.get("type")
    options = field.get("options") or []
    if value in (None, ""):
        return None
    if kind in ("select", "radio") and options:
        synonyms = OCCUPATION_SYNONYMS.get(values.get("_occupation_code"), []) if key == "occupation_status" else None
        if key == "study_year":
            digits = re.findall(r"\d+", str(value))
            if digits:
                n = int(digits[0])
                synonyms = [f"year {n}", f"{n}", f"{n}st year", f"{n}nd year", f"{n}rd year", f"{n}th year",
                            ["first", "second", "third", "fourth", "fifth", "sixth"][min(n, 6) - 1] + " year"]
        return best_option(options, value, synonyms)
    if kind == "checkbox_group" and options:
        choice = best_option(options, value)
        return [choice] if choice else None
    if kind == "checkbox":
        return None  # single checkboxes are consent-like; never guess
    if kind == "number":
        digits = re.findall(r"\d+(?:\.\d+)?", str(value))
        return digits[0] if digits else None
    if kind == "date":
        return value if key in ("date_of_birth", "passport_expiry") else None
    return str(value)


def map_fields(fields: list[dict], profile, saved_answers=(), event_title: str = "") -> list[dict]:
    """Return new field dicts with value, source, profile_key and confidence filled in."""
    values = profile_values(profile)
    context = {**values, "event_title": event_title or "this event"}
    answers = list(saved_answers)
    mapped = []
    for original in fields:
        field = dict(original)
        field.update({"value": None, "source": "none", "profile_key": None, "confidence": 0.0})
        label = field.get("label", "")

        # 1. Saved answers are explicit choices by the person, so they beat guesses.
        best_answer, best_score = None, 0.0
        for answer in answers:
            score = similarity(label, answer.question) if label else 0
            if score > best_score:
                best_answer, best_score = answer, score
        if best_answer and best_score >= 0.78:
            raw = render_template(best_answer.answer, context)
            if field["type"] == "checkbox":
                value = normalize(raw) in {"yes", "true", "y", "1", "on", "checked", "agree", "i agree"}
            else:
                value = _coerce(field, raw, None, values) if field["type"] in (
                    "select", "radio", "checkbox_group") else raw
            if value not in (None, "", []):
                field.update(value=value, source="saved", confidence=round(best_score, 2),
                             saved_answer_id=best_answer.id)
                mapped.append(field)
                continue

        # 2. Profile data.
        key, confidence = guess_profile_key(field)
        if key and field["type"] == "file":
            key = "cv"
        if key:
            field["profile_key"] = key
            value = values.get(key)
            if key == "cv":
                if values.get("cv"):
                    field.update(value=values["cv"], source="profile", confidence=confidence)
            else:
                coerced = _coerce(field, value, key, values)
                if coerced not in (None, "", []):
                    field.update(value=coerced, source="profile", confidence=confidence)

        if field["type"] == "checkbox" and any(re.search(p, normalize(label)) for p in CONSENT_PATTERNS):
            field["consent"] = True
        mapped.append(field)
    return mapped
