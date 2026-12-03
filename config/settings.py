"""Centralized framework configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None:
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for MoveOn test execution."""

    base_url: str = os.getenv("BASE_URL", "https://moveon.global/BD_en").rstrip("/")
    auth_base_url: str = os.getenv("AUTH_BASE_URL", "https://moveon.global/auth").rstrip("/")
    browser: str = os.getenv("BROWSER", "chromium").strip().lower()
    headless: bool = _parse_bool(os.getenv("HEADLESS"), default=True)
    slow_mo: int = _parse_int(os.getenv("SLOW_MO"), default=0)
    default_timeout: int = _parse_int(os.getenv("DEFAULT_TIMEOUT"), default=15000)
    navigation_timeout: int = _parse_int(os.getenv("NAVIGATION_TIMEOUT"), default=30000)
    viewport_width: int = _parse_int(os.getenv("VIEWPORT_WIDTH"), default=1440)
    viewport_height: int = _parse_int(os.getenv("VIEWPORT_HEIGHT"), default=900)
    capture_screenshot_on_failure: bool = _parse_bool(
        os.getenv("CAPTURE_SCREENSHOT_ON_FAILURE"), default=True
    )
    capture_trace_on_failure: bool = _parse_bool(
        os.getenv("CAPTURE_TRACE_ON_FAILURE"), default=True
    )
    log_level: str = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    test_user_email: str = os.getenv("TEST_USER_EMAIL", "").strip()
    test_user_password: str = os.getenv("TEST_USER_PASSWORD", "").strip()

    # Standard artifact directories
    project_root: Path = PROJECT_ROOT
    reports_dir: Path = PROJECT_ROOT / "reports"
    traces_dir: Path = PROJECT_ROOT / "reports" / "traces"
    screenshots_dir: Path = PROJECT_ROOT / "screenshots"
    logs_dir: Path = PROJECT_ROOT / "logs"
    test_data_dir: Path = PROJECT_ROOT / "test_data"

    # Discovered route paths on MoveOn Bangladesh (EN)
    login_url: str = f"{auth_base_url}/login?return_to=%2FBD_en"
    registration_url: str = f"{auth_base_url}/registration?return_to=/BD_en"
    recovery_url: str = f"{auth_base_url}/recovery"
    cost_calculator_url: str = f"{base_url}/cost-calculation"
    ship_for_me_landing_url: str = f"{base_url}/ship-for-me-request"
    ship_for_me_form_url: str = f"{base_url}/ship-for-me"
    rfq_url: str = f"{base_url}/request-for-quotation"
    talk_to_expert_url: str = f"{base_url}/talk-to-expert"
    contact_us_url: str = f"{base_url}/contact-us"
    product_list_url: str = f"{base_url}/product-list?region_locale=BD_en&page=1&per_page=40"


settings = Settings()
