"""Read an event page: event details plus the registration form and its fields."""
import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, Tag

SKIP_INPUT_TYPES = {"submit", "button", "reset", "image", "search"}
NEGATIVE_FORM_HINTS = ("search", "login", "log in", "sign in", "signin", "newsletter", "subscribe", "password", "cookie")


# --------------------------------------------------------------------------- event details
def _jsonld_events(soup):
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                if "@graph" in item:
                    stack.extend(item["@graph"])
                kind = item.get("@type", "")
                kinds = kind if isinstance(kind, list) else [kind]
                if any(str(k).endswith("Event") for k in kinds):
                    yield item
            elif isinstance(item, list):
                stack.extend(item)


def _location_text(location):
    if isinstance(location, list):
        location = location[0] if location else None
    if isinstance(location, str):
        return location
    if isinstance(location, dict):
        name = location.get("name", "")
        address = location.get("address", "")
        if isinstance(address, dict):
            address = ", ".join(str(address.get(k)) for k in
                                ("streetAddress", "addressLocality", "addressCountry") if address.get(k))
        if location.get("@type") == "VirtualLocation":
            return name or "Online"
        return ", ".join(p for p in [name, address] if p)
    return ""


def extract_event(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    event = {"title": "", "start": None, "end": None, "location": "", "image": "", "description": ""}

    for item in _jsonld_events(soup):
        event["title"] = item.get("name") or event["title"]
        event["start"] = item.get("startDate") or event["start"]
        event["end"] = item.get("endDate") or event["end"]
        event["location"] = _location_text(item.get("location")) or event["location"]
        image = item.get("image")
        if isinstance(image, list):
            image = image[0] if image else ""
        if isinstance(image, dict):
            image = image.get("url", "")
        event["image"] = image or event["image"]
        event["description"] = (item.get("description") or "")[:2000]
        break

    def meta(*names):
        for name in names:
            tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
            if tag and tag.get("content"):
                return tag["content"].strip()
        return ""

    event["title"] = event["title"] or meta("og:title", "twitter:title") or (
        soup.title.get_text(strip=True) if soup.title else "")
    event["image"] = event["image"] or meta("og:image", "twitter:image")
    event["description"] = event["description"] or meta("og:description", "description")[:2000]
    if event["image"]:
        event["image"] = urljoin(url, event["image"])
    if not event["title"]:
        event["title"] = urlparse(url).netloc
    return event


# --------------------------------------------------------------------------- generic HTML forms
def _clean(text):
    return re.sub(r"\s+", " ", text or "").strip(" *: ")


def _label_for(el: Tag, soup: BeautifulSoup) -> str:
    if el.get("id"):
        label = soup.find("label", attrs={"for": el["id"]})
        if label:
            return _clean(label.get_text(" "))
    parent_label = el.find_parent("label")
    if parent_label:
        text = _clean(parent_label.get_text(" "))
        if text:
            return text
    for attr in ("aria-label", "placeholder", "title", "data-label"):
        if el.get(attr):
            return _clean(el[attr])
    labelled_by = el.get("aria-labelledby")
    if labelled_by:
        ref = soup.find(id=labelled_by.split()[0])
        if ref:
            return _clean(ref.get_text(" "))
    # Text right before the field inside the same wrapper (common in hand-made forms).
    wrapper = el.parent
    for _ in range(3):
        if wrapper is None:
            break
        text = _clean(wrapper.find(string=True, recursive=True) or "")
        if text and len(text) < 120:
            return text
        wrapper = wrapper.parent
    return _clean(el.get("name", "").replace("_", " ").replace("-", " "))


def _group_label(el: Tag, soup: BeautifulSoup) -> str:
    fieldset = el.find_parent("fieldset")
    if fieldset and fieldset.find("legend"):
        return _clean(fieldset.find("legend").get_text(" "))
    group = el.find_parent(attrs={"role": ["radiogroup", "group"]})
    if group:
        if group.get("aria-label"):
            return _clean(group["aria-label"])
        if group.get("aria-labelledby"):
            ref = soup.find(id=group["aria-labelledby"].split()[0])
            if ref:
                return _clean(ref.get_text(" "))
    return _clean(el.get("name", "").replace("_", " ").replace("-", " "))


def _css_selector(el: Tag) -> str:
    if el.get("id"):
        return f"#{el['id']}" if re.fullmatch(r"[A-Za-z][\w-]*", el["id"]) else f'[id="{el["id"]}"]'
    if el.get("name"):
        return f'{el.name}[name="{el["name"]}"]'
    return el.name


def parse_form(form: Tag, soup: BeautifulSoup, page_url: str) -> dict:
    action = urljoin(page_url, form.get("action") or page_url)
    method = (form.get("method") or "get").lower()
    enctype = form.get("enctype") or "application/x-www-form-urlencoded"
    hidden, fields, groups = {}, [], {}

    for el in form.find_all(["input", "select", "textarea"]):
        name = el.get("name")
        tag = el.name
        kind = (el.get("type") or "text").lower() if tag == "input" else tag
        if kind in SKIP_INPUT_TYPES or el.has_attr("disabled"):
            continue
        if kind == "hidden":
            if name:
                hidden[name] = el.get("value", "")
            continue
        if not name:
            continue
        required = el.has_attr("required") or el.get("aria-required") == "true"

        if kind in ("radio", "checkbox"):
            option = {"value": el.get("value", "on"), "label": _label_for(el, soup)}
            same_name = form.find_all("input", attrs={"name": name, "type": kind})
            if kind == "checkbox" and len(same_name) == 1:
                fields.append({
                    "key": name, "name": name, "label": _label_for(el, soup), "type": "checkbox",
                    "required": required, "options": [option], "selector": _css_selector(el),
                })
                continue
            group = groups.get(name)
            if not group:
                group = {
                    "key": name, "name": name, "label": _group_label(el, soup),
                    "type": "radio" if kind == "radio" else "checkbox_group",
                    "required": required, "options": [], "selector": f'input[name="{name}"]',
                }
                groups[name] = group
                fields.append(group)
            group["options"].append(option)
            group["required"] = group["required"] or required
            continue

        field = {
            "key": name, "name": name, "label": _label_for(el, soup),
            "type": {"select": "select", "textarea": "textarea"}.get(kind, kind),
            "required": required, "selector": _css_selector(el),
            "placeholder": el.get("placeholder", ""), "html_id": el.get("id", ""),
        }
        if kind == "select":
            field["options"] = [
                {"value": opt.get("value", opt.get_text(strip=True)), "label": _clean(opt.get_text(" "))}
                for opt in el.find_all("option")
                if not opt.has_attr("disabled")
            ]
            field["multiple"] = el.has_attr("multiple")
        if kind == "file":
            field["accept"] = el.get("accept", "")
        fields.append(field)

    return {"action": action, "method": method, "enctype": enctype, "hidden": hidden, "fields": fields}


def _score_form(form: Tag, parsed: dict) -> float:
    text = " ".join([form.get("id", ""), " ".join(form.get("class", [])), form.get("action", ""),
                     form.get_text(" ")[:400]]).lower()
    score = len(parsed["fields"]) * 2
    if any(hint in text for hint in NEGATIVE_FORM_HINTS):
        score -= 8
    if any(w in text for w in ("register", "registration", "rsvp", "apply", "application", "ticket", "attend")):
        score += 6
    if any(f["type"] == "email" for f in parsed["fields"]):
        score += 3
    if any(f["type"] == "password" for f in parsed["fields"]):
        score -= 20
    return score


def find_registration_form(html: str, page_url: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    best, best_score = None, 0.0
    for form in soup.find_all("form"):
        parsed = parse_form(form, soup, page_url)
        if not parsed["fields"]:
            continue
        score = _score_form(form, parsed)
        if score > best_score:
            best, best_score = parsed, score
    return best


def find_registration_links(html: str, page_url: str, limit: int = 5) -> list[str]:
    """Links like "Register" / "Apply" / "Get tickets" that likely lead to the real form."""
    soup = BeautifulSoup(html, "html.parser")
    words = ("register", "registration", "apply", "rsvp", "get ticket", "tickets", "sign up", "attend", "join")
    links = []
    for a in soup.find_all("a", href=True):
        text = _clean(a.get_text(" ")).lower()
        href = a["href"]
        if href.startswith(("#", "mailto:", "javascript:")):
            continue
        if any(w in text for w in words) or "forms.gle" in href or "docs.google.com/forms" in href:
            full = urljoin(page_url, href)
            if full != page_url and full not in links:
                links.append(full)
    links.sort(key=lambda u: 0 if ("forms.gle" in u or "docs.google.com/forms" in u) else 1)
    return links[:limit]


# --------------------------------------------------------------------------- Google Forms
GOOGLE_TYPES = {0: "text", 1: "textarea", 2: "radio", 3: "select", 4: "checkbox_group",
                5: "radio", 9: "date", 10: "time", 13: "file"}
GOOGLE_SKIP = {6, 7, 8, 11, 12}  # title/description, grid, section header, image, video


def is_google_form(url: str) -> bool:
    host = urlparse(url).netloc
    return ("docs.google.com" in host and "/forms/" in url) or host == "forms.gle"


def parse_google_form(html: str, url: str) -> dict | None:
    match = re.search(r"FB_PUBLIC_LOAD_DATA_\s*=\s*(\[.*?\]);\s*</script>", html, re.S)
    if not match:
        return None
    data = json.loads(match.group(1))
    info = data[1]
    items = info[1] or []
    fields = []
    page_count = 1
    for item in items:
        item_type = item[3] if len(item) > 3 else None
        if item_type == 8:
            page_count += 1
        if item_type in GOOGLE_SKIP or item_type is None or not item[4]:
            continue
        title = _clean(item[1] or "")
        for entry in item[4]:
            entry_id = entry[0]
            options = []
            if len(entry) > 1 and entry[1]:
                options = [{"value": o[0], "label": o[0]} for o in entry[1] if o and o[0] != ""]
            fields.append({
                "key": f"entry.{entry_id}", "name": f"entry.{entry_id}", "label": title,
                "type": GOOGLE_TYPES.get(item_type, "text"), "required": bool(len(entry) > 2 and entry[2]),
                "options": options, "description": _clean(item[2] or "") if len(item) > 2 else "",
            })

    settings = info[10] if len(info) > 10 and info[10] else []
    collects_email = bool(len(settings) > 6 and settings[6] in (2, 3)) or 'name="emailAddress"' in html
    if collects_email:
        fields.insert(0, {"key": "emailAddress", "name": "emailAddress", "label": "Email",
                          "type": "email", "required": True, "options": []})
    requires_login = "ServiceLogin" in html and "accounts.google.com" in html and not fields

    fbzx = re.search(r'name="fbzx" value="([^"]+)"', html)
    action = re.sub(r"/viewform.*$", "/formResponse", url.split("?")[0])
    return {
        "action": action, "method": "post", "enctype": "application/x-www-form-urlencoded",
        "hidden": {"fvv": "1", "fbzx": fbzx.group(1) if fbzx else "",
                   "pageHistory": ",".join(str(i) for i in range(page_count))},
        "fields": fields, "title": _clean(info[8] if len(info) > 8 and info[8] else data[3] if len(data) > 3 else ""),
        "description": _clean(info[0] or ""), "requires_login": requires_login,
        "has_file_upload": any(f["type"] == "file" for f in fields),
    }
