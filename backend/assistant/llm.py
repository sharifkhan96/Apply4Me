"""Talk to an open-source model served by Ollama (https://ollama.com). Everything stays on your machine."""
import logging
import time

import requests
from django.conf import settings

log = logging.getLogger(__name__)
_tags = {"at": 0.0, "models": []}


class LLMUnavailable(Exception):
    pass


def installed_models() -> list[str]:
    if time.time() - _tags["at"] < 60:
        return _tags["models"]
    try:
        r = requests.get(f"{settings.OLLAMA_URL.rstrip('/')}/api/tags", timeout=3)
        r.raise_for_status()
        _tags["models"] = [m["name"] for m in r.json().get("models", [])]
    except (requests.RequestException, ValueError):
        _tags["models"] = []
    _tags["at"] = time.time()
    return _tags["models"]


def pick_model() -> str | None:
    models = installed_models()
    wanted = settings.OLLAMA_MODEL
    if wanted in models or f"{wanted}:latest" in models:
        return wanted
    return models[0] if models else None


def status() -> dict:
    model = pick_model()
    return {"available": bool(model), "model": model, "configured": settings.OLLAMA_MODEL,
            "installed": installed_models(), "url": settings.OLLAMA_URL}


def chat(messages: list[dict], tools: list | None = None, temperature=0.4, max_tokens=500) -> dict:
    model = pick_model()
    if not model:
        raise LLMUnavailable("No local model found. Install Ollama and run: ollama pull qwen2.5:7b")
    body = {"model": model, "messages": messages, "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens}}
    if tools:
        body["tools"] = tools
    try:
        r = requests.post(f"{settings.OLLAMA_URL.rstrip('/')}/api/chat", json=body, timeout=120)
    except requests.RequestException as exc:
        raise LLMUnavailable(f"Couldn't reach Ollama at {settings.OLLAMA_URL} ({exc.__class__.__name__}).")
    if r.status_code == 400 and tools:  # model without tool support: retry plainly
        return chat(messages, None, temperature, max_tokens)
    if r.status_code >= 400:
        raise LLMUnavailable(f"Ollama error {r.status_code}: {r.text[:200]}")
    return r.json().get("message", {})
