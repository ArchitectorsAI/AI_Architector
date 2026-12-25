# -*- coding: utf-8 -*-
"""Web/HTML generation service used by the desktop workspace."""
from __future__ import annotations

import re

from ai.local_model_client import local_model
from ai.web_fallback import generate_web_fallback

WEB_SYSTEM_PROMPT = (
    "You are a professional front-end engineer. Generate exactly ONE complete, "
    "self-contained index.html file. Put CSS inside one style tag and JavaScript "
    "inside one script tag. Do not use external libraries, CDNs, network requests, "
    "build tools, or placeholder sections. The result must be responsive, visually "
    "polished, accessible, and have working interactions. Return only one ```html "
    "code block with no explanation."
)


def extract_html_code(raw: str) -> str:
    """Extract a complete HTML document from a model response."""
    text = str(raw or "").strip()
    if not text:
        return ""

    fenced = re.findall(r"```(?:html)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    candidates = fenced or [text]
    for candidate in candidates:
        candidate = candidate.strip()
        if re.search(r"<!doctype\s+html|<html[\s>]", candidate, flags=re.IGNORECASE):
            return candidate
    return candidates[0].strip()


def is_valid_html(code: str) -> bool:
    value = str(code or "")
    return (
        len(value) >= 80
        and bool(re.search(r"<!doctype\s+html|<html[\s>]", value, flags=re.IGNORECASE))
        and bool(re.search(r"</html\s*>", value, flags=re.IGNORECASE))
    )


def generate_web_code(prompt: str, log=None) -> tuple[str, str]:
    """Generate a Web project and return ``(code, source)``.

    The local model is used when available.  If it is unavailable or returns an
    invalid response, a deterministic offline template keeps the feature usable.
    """
    def report(message: str) -> None:
        if callable(log):
            log(message)

    report("[AI] Запит Web-проєкту до локальної моделі…")
    raw = ""
    try:
        raw = local_model.generate_response(prompt, WEB_SYSTEM_PROMPT)
    except Exception as error:
        report(f"[AI] Локальна модель недоступна: {error}")

    code = extract_html_code(raw or "")
    if is_valid_html(code):
        report("[AI] Web-проєкт згенеровано та структуру перевірено.")
        return code, "Локальна AI-модель"

    report("[AI] Використано детермінований Web-шаблон без зовнішніх залежностей.")
    return generate_web_fallback(prompt), "Офлайн Web-шаблон"
