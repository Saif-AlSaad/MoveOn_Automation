"""General-purpose test helper utilities for URL checks and Allure metadata."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import allure


def get_query_param(url: str, param: str) -> str | None:
    """Extract a single query string parameter value from a URL."""
    parsed = urlparse(url)
    values = parse_qs(parsed.query).get(param)
    return values[0] if values else None


def attach_text(name: str, content: str) -> None:
    """Attach diagnostic text to the current Allure test case."""
    allure.attach(
        content,
        name=name,
        attachment_type=allure.attachment_type.TEXT,
    )


def normalize_whitespace(text: str) -> str:
    """Collapse internal whitespace for stable text comparisons."""
    return " ".join(text.split())
