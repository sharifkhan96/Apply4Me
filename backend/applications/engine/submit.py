"""Submit forms over plain HTTP (classic HTML forms and Google Forms)."""
import re
from pathlib import Path

from bs4 import BeautifulSoup

from .discover import find_registration_form, parse_google_form
from .http import get, new_session

ERROR_HINTS = re.compile(r"(is required|required field|invalid|please (enter|fill|correct)|error)", re.I)
SUCCESS_HINTS = re.compile(
    r"thank|registered|response has been recorded|received|success|confirmed|you'?re in|see you", re.I)


def _encode(fields: list[dict], values: dict) -> list[tuple[str, str]]:
    pairs = []
    for field in fields:
        value = values.get(field["key"])
        name = field["name"]
        kind = field["type"]
        if value in (None, "", []) or kind == "file":
            continue
        if kind == "checkbox":
            if value is True or str(value).lower() in {"true", "on", "yes", "1"}:
                pairs.append((name, field["options"][0]["value"] if field.get("options") else "on"))
        elif isinstance(value, list):
            pairs.extend((name, str(v)) for v in value)
        else:
            pairs.append((name, str(value)))
    return pairs


def submit_html_form(url: str, fields: list[dict], values: dict, cv_path: str | None) -> dict:
    """Re-open the page (fresh cookies + CSRF tokens) and post the form."""
    session = new_session()
    page = get(session, url)
    page.raise_for_status()
    form = find_registration_form(page.text, page.url)
    if not form:
        return {"ok": False, "status": page.status_code, "message": "The form is gone from the page."}

    data = list(form["hidden"].items()) + _encode(fields, values)
    files = None
    file_field = next((f for f in form["fields"] if f["type"] == "file"), None)
    if file_field and cv_path:
        files = {file_field["name"]: (Path(cv_path).name, open(cv_path, "rb"))}
    try:
        if form["method"] == "post":
            response = session.post(form["action"], data=data, files=files, headers={"Referer": page.url},
                                    timeout=30, allow_redirects=True)
        else:
            response = session.get(form["action"], params=data, timeout=30)
    finally:
        if files:
            files[file_field["name"]][1].close()

    text = BeautifulSoup(response.text, "html.parser").get_text(" ")[:5000]
    confirmed = bool(SUCCESS_HINTS.search(text))
    same_form_again = bool(find_registration_form(response.text, response.url)) and not confirmed
    ok = response.status_code < 400 and not same_form_again
    if ok:
        message = "Submitted successfully." if confirmed else "Submitted. The site didn't show a clear confirmation."
    elif same_form_again:
        match = ERROR_HINTS.search(text)
        message = "The site sent the form back" + (f" ({match.group(0)})." if match else ".")
    else:
        message = f"The site answered with HTTP {response.status_code}."
    return {"ok": ok, "confirmed": confirmed, "status": response.status_code, "final_url": response.url,
            "message": message}


def submit_google_form(url: str, fields: list[dict], values: dict) -> dict:
    session = new_session()
    page = get(session, url)
    form = parse_google_form(page.text, page.url) if page.ok else None
    if not form:
        return {"ok": False, "status": page.status_code, "message": "Could not reopen the Google Form."}

    data = list(form["hidden"].items())
    for field in fields:
        value = values.get(field["key"])
        if value in (None, "", []):
            continue
        if field["type"] == "date" and re.match(r"\d{4}-\d{2}-\d{2}", str(value)):
            y, m, d = str(value)[:10].split("-")
            data += [(f"{field['name']}_year", y), (f"{field['name']}_month", str(int(m))),
                     (f"{field['name']}_day", str(int(d)))]
        elif field["type"] == "time" and ":" in str(value):
            h, mi = str(value).split(":")[:2]
            data += [(f"{field['name']}_hour", h), (f"{field['name']}_minute", mi)]
        elif isinstance(value, list):
            data += [(field["name"], str(v)) for v in value]
        else:
            data.append((field["name"], str(value)))

    response = session.post(form["action"], data=data, headers={"Referer": page.url}, timeout=30)
    recorded = response.ok and ("freebirdFormviewerViewResponseConfirmationMessage" in response.text
                                or "response has been recorded" in response.text.lower()
                                or "/formResponse" in response.url and "FB_PUBLIC_LOAD_DATA_" not in response.text)
    if recorded:
        return {"ok": True, "confirmed": True, "status": response.status_code, "final_url": response.url,
                "message": "Google Forms recorded your response."}
    if response.status_code in (401, 403) or "accounts.google.com" in response.url:
        return {"ok": False, "status": response.status_code,
                "message": "This Google Form requires signing in to Google. Use the autofill bookmarklet."}
    return {"ok": False, "status": response.status_code,
            "message": "Google Forms didn't accept the response. A required answer may be missing or invalid."}
