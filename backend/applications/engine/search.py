"""Find the event page when the person only gave a name."""
from urllib.parse import parse_qs, unquote, urlparse

import requests
from bs4 import BeautifulSoup
from django.conf import settings

from .http import USER_AGENT

EVENT_HOSTS = {
    "lu.ma": 30, "luma.com": 30, "eventbrite.com": 25, "eventbrite.co.uk": 25, "eventbrite.de": 25,
    "meetup.com": 22, "docs.google.com": 20, "forms.gle": 20, "tally.so": 18, "typeform.com": 18,
    "devpost.com": 18, "mlh.io": 15, "hopin.com": 12, "tito.io": 15, "ti.to": 15, "pretix.eu": 15,
    "airtable.com": 10, "jotform.com": 14, "partiful.com": 18, "sessionize.com": 12,
}
EVENT_WORDS = ("register", "registration", "apply", "rsvp", "ticket", "sign up", "event", "hackathon", "meetup")


def _host_score(url: str) -> int:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    for known, score in EVENT_HOSTS.items():
        if host == known or host.endswith("." + known):
            return score
    return 0


def _unwrap(href: str) -> str:
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        target = parse_qs(parsed.query).get("uddg", [""])[0]
        return unquote(target)
    return href


def _rank(query: str, raw: list[tuple[str, str, str]], limit: int) -> list[dict]:
    results, seen = [], set()
    words = [w for w in query.lower().split() if len(w) > 2]
    for position, (url, title, snippet) in enumerate(raw):
        if not url.startswith("http") or url in seen or "duckduckgo.com" in url:
            continue
        seen.add(url)
        text = f"{title} {snippet}".lower()
        score = _host_score(url) + 10 * sum(w in text for w in words) / max(len(words), 1)
        score += 4 * sum(w in text for w in EVENT_WORDS) - position
        results.append({"url": url, "title": title, "snippet": snippet, "score": round(score, 1)})
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]


def _brave(query: str) -> list[tuple[str, str, str]]:
    """Brave Search API (official, free tier): https://api.search.brave.com"""
    response = requests.get(
        "https://api.search.brave.com/res/v1/web/search",
        params={"q": f"{query} event registration", "count": 10},
        headers={"Accept": "application/json", "X-Subscription-Token": settings.SEARCH_API_KEY},
        timeout=settings.APPLY_HTTP_TIMEOUT,
    )
    response.raise_for_status()
    items = response.json().get("web", {}).get("results", [])
    return [(i.get("url", ""), i.get("title", ""), BeautifulSoup(i.get("description", ""), "html.parser").get_text())
            for i in items]


def _duckduckgo(query: str) -> list[tuple[str, str, str]]:
    """Best effort, keyless. Often rate limited; configure SEARCH_API_KEY for reliable results."""
    response = requests.post("https://html.duckduckgo.com/html/", data={"q": f"{query} event registration"},
                             headers={"User-Agent": USER_AGENT}, timeout=settings.APPLY_HTTP_TIMEOUT)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    raw = []
    for item in soup.select(".result"):
        link = item.select_one("a.result__a")
        if link and link.get("href"):
            snippet = item.select_one(".result__snippet")
            raw.append((_unwrap(link["href"]), link.get_text(" ", strip=True),
                        snippet.get_text(" ", strip=True) if snippet else ""))
    return raw


def search_event(query: str, limit: int = 6) -> list[dict]:
    """Return ranked candidate pages: [{url, title, snippet, score}]."""
    raw = _brave(query) if settings.SEARCH_API_KEY else _duckduckgo(query)
    return _rank(query, raw, limit)
