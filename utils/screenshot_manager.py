"""Screenshot management utility with Allure attachment integration."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import allure

from config.settings import settings
from utils.logger import get_logger

if TYPE_CHECKING:
    from playwright.sync_api import Page

logger = get_logger(__name__)


def _sanitize_name(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", name).strip("_")[:120]


def capture_screenshot(
    page: Page,
    test_name: str,
    label: str = "failure",
    full_page: bool = True,
    attach_to_allure: bool = True,
) -> Path | None:
    """Capture a PNG screenshot to screenshots/ and optionally attach to Allure."""
    try:
        settings.screenshots_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = _sanitize_name(f"{test_name}_{label}_{timestamp}")
        filepath = settings.screenshots_dir / f"{safe_name}.png"
        png_bytes = page.screenshot(path=str(filepath), full_page=full_page)

        if attach_to_allure:
            allure.attach(
                png_bytes,
                name=f"{test_name} - {label}",
                attachment_type=allure.attachment_type.PNG,
            )

        logger.info("Saved screenshot: %s", filepath)
        return filepath
    except Exception as exc:
        logger.warning("Unable to capture screenshot for %s: %s", test_name, exc)
        return None
