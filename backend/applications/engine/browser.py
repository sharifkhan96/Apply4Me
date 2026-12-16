"""Real-browser driver (Playwright + headless Chromium) for JavaScript-rendered forms:
Microsoft Forms, Luma, Tally, Typeform, Eventbrite checkout pages and most modern sites."""
import logging
import re
from functools import lru_cache
from pathlib import Path

from django.conf import settings

log = logging.getLogger(__name__)
COLLECTOR = (Path(__file__).resolve().parent.parent / "assets" / "collector.js").read_text()
SUCCESS_WORDS = re.compile(
    r"thank you|thanks for|you'?re (in|registered|going|on the list)|registration (complete|confirmed|successful)|"
    r"response (has been )?(recorded|submitted)|we('ve| have) received|successfully|confirmed|see you there|"
    r"application (received|submitted)|on the waitlist|pending approval",
    re.I,
)
TIMEOUT_MS = 30_000


@lru_cache(maxsize=1)
def available() -> bool:
    if not settings.APPLY_USE_BROWSER:
        return False
    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except ImportError:
        return False
    return True


def _open(playwright, url):
    browser = playwright.chromium.launch(headless=True)
    context = browser.new_context(
        locale="en-US",
        user_agent=("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0 Safari/537.36"),
        viewport={"width": 1280, "height": 900},
    )
    page = context.new_page()
    page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
    _settle(page)
    return browser, page


def _settle(page):
    try:
        page.wait_for_load_state("networkidle", timeout=8_000)
    except Exception:  # long-polling pages never go idle; that is fine
        pass
    page.wait_for_timeout(600)


def _scan(page):
    page.evaluate(COLLECTOR)
    return page.evaluate("window.__A4M.collect()")


def _reveal_form(page):
    """Click an obvious "Register"/"RSVP" button when the form is behind it."""
    for pattern in [r"^(register|rsvp|request to join|apply|get tickets?|sign up|join)\b"]:
        try:
            button = page.get_by_role("button", name=re.compile(pattern, re.I)).first
            if button.is_visible(timeout=1_000):
                button.click()
                _settle(page)
                return True
            link = page.get_by_role("link", name=re.compile(pattern, re.I)).first
            if link.is_visible(timeout=500):
                link.click()
                _settle(page)
                return True
        except Exception:
            continue
    return False


def collect(url: str) -> dict:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser, page = _open(p, url)
        try:
            fields = _scan(page)
            revealed = False
            if len([f for f in fields if f["type"] not in ("checkbox",)]) < 1:
                revealed = _reveal_form(page)
                if revealed:
                    fields = _scan(page)
            return {"html": page.content(), "final_url": page.url, "fields": fields, "revealed": revealed}
        finally:
            browser.close()


def submit(url: str, values: dict, cv_path: str | None, map_more=None, max_pages: int = 6,
           revealed: bool = False) -> dict:
    """Fill the form page by page and submit it.

    values: {field key: value} for the first page. map_more(fields) -> values for later pages.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser, page = _open(p, url)
        try:
            fields = _scan(page)
            if revealed or not fields:
                if _reveal_form(page):
                    fields = _scan(page)
            log_pages = []
            current = values
            for page_no in range(max_pages):
                result = page.evaluate("(v) => window.__A4M.fill(v)", current)
                if cv_path:
                    for key in page.evaluate("window.__A4M.fileInputs()"):
                        handle = page.evaluate_handle(f"window.__A4M.refs()['{key}'][0]")
                        handle.as_element().set_input_files(cv_path)
                        result["filled"].append(key)
                action = page.evaluate("window.__A4M.advance(false)")
                log_pages.append({"page": page_no + 1, "filled": len(result["filled"]), "action": action})
                if not action:
                    return {"ok": False, "final_url": page.url, "pages": log_pages,
                            "message": "Filled the form but could not find a submit button."}
                _settle(page)
                invalid = page.evaluate(
                    "document.querySelectorAll('input:invalid, textarea:invalid, select:invalid, [aria-invalid=\"true\"]').length")
                if action == "submit":
                    text = page.inner_text("body")[:4000]
                    ok = bool(SUCCESS_WORDS.search(text)) or (not invalid and page.url != url)
                    message = "Submitted successfully." if ok else (
                        "The site still shows errors after submitting." if invalid
                        else "Submitted, but the site did not show a clear confirmation.")
                    return {"ok": ok or not invalid, "confirmed": ok, "final_url": page.url,
                            "pages": log_pages, "message": message, "page_text": text[:1500]}
                fields = _scan(page)
                if invalid and page_no and not fields:
                    break
                current = map_more(fields) if map_more else {}
            return {"ok": False, "final_url": page.url, "pages": log_pages,
                    "message": "Gave up after too many pages."}
        finally:
            browser.close()
