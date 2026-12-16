"""Turn what a person typed or said into something we can act on.

Examples:
    "https://lu.ma/abc"                                   -> url
    "hey, apply for me to the AI Tinkerers Berlin meetup" -> query "AI Tinkerers Berlin meetup"
    "make an application for HackZurich 2026"            -> query "HackZurich 2026"
    "register me at eventbrite.com/e/123"                 -> url https://eventbrite.com/e/123
"""
import re
from dataclasses import dataclass, field

URL_RE = re.compile(r"https?://[^\s<>\"']+", re.I)
BARE_DOMAIN_RE = re.compile(
    r"(?<![@\w.-])((?:[a-z0-9-]+\.)+(?:com|org|net|io|co|me|ma|so|app|dev|ai|events?|eu|de|uk|fr|nl|ch|at|gle|ly|xyz|tech)"
    r"(?:/[^\s<>\"']*)?)",
    re.I,
)

# Filler that surrounds the event name in spoken or typed commands, longest first.
LEADING_PHRASES = [
    r"(?:hey|hi|hello|ok|okay|yo)\b[\s,!.]*(?:apply4me|apply 4 me|apply for me)?[\s,!.]*",
    r"(?:can|could|would) you(?: please)?",
    r"please",
    r"(?:go ahead and )?(?:make|create|submit|send|fill(?: out| in)?|do) (?:an? |my )?(?:application|registration|sign ?up|rsvp|form)s?(?: for me)?(?: for| to| at)?",
    r"(?:apply|register|sign(?: me)? up|rsvp|enroll|enrol)(?: me)?(?: for me)?(?: to| for| at| on| in)?",
    r"(?:get|put) me (?:in(?:to)?|on|a (?:spot|ticket|seat))(?: for| at| to)?",
    r"me",
    r"(?:the )?(?:event|website|site|page|link)(?: called| named)?",
    r"for me",
    r"(?:to|for|at|on|in)",
    r"the",
]
TRAILING_PHRASES = [
    r"(?:for me|please|thanks|thank you|asap|now|right now|immediately|quickly)",
    r"(?:event|website|site|page|link)",
]


@dataclass
class ParsedCommand:
    raw: str
    url: str | None = None
    query: str | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def kind(self):
        return "url" if self.url else ("query" if self.query else "empty")


def _strip_phrases(text: str) -> str:
    previous = None
    while previous != text:
        previous = text
        for phrase in LEADING_PHRASES:
            text = re.sub(rf"^\s*{phrase}\b[\s,:!.-]*", "", text, flags=re.I)
        for phrase in TRAILING_PHRASES:
            text = re.sub(rf"[\s,!.-]*\b{phrase}\s*[.!?]*\s*$", "", text, flags=re.I)
    return text.strip(" \t\n,.!?:;\"'")


def parse_command(raw: str) -> ParsedCommand:
    text = (raw or "").strip()
    parsed = ParsedCommand(raw=text)
    if not text:
        return parsed

    match = URL_RE.search(text)
    if match:
        parsed.url = match.group(0).rstrip(").,!?;")
        return parsed

    match = BARE_DOMAIN_RE.search(text)
    if match and "@" not in match.group(0):
        parsed.url = "https://" + match.group(1).rstrip(").,!?;")
        return parsed

    query = _strip_phrases(text)
    parsed.query = query or None
    return parsed
