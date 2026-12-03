"""Pytest configuration, CLI options, browser lifecycle fixtures, and failure hooks."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Generator

import allure
import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from config.settings import settings
from utils.logger import get_logger
from utils.screenshot_manager import capture_screenshot

logger = get_logger(__name__)

SUPPORTED_BROWSERS = ("chromium", "firefox", "webkit")


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register custom CLI options for browser, headed mode, slow-mo, and base URL."""
    group = parser.getgroup("moveon", "MoveOn Playwright automation options")
    group.addoption(
        "--browser-name",
        action="store",
        default=settings.browser,
        choices=SUPPORTED_BROWSERS,
        help="Target browser engine: chromium, firefox, or webkit.",
    )
    group.addoption(
        "--headed",
        action="store_true",
        default=not settings.headless,
        help="Run browser in headed mode (overrides HEADLESS env var).",
    )
    group.addoption(
        "--slow-mo",
        action="store",
        type=int,
        default=settings.slow_mo,
        help="Slow down Playwright operations by N milliseconds.",
    )
    group.addoption(
        "--target-url",
        action="store",
        default=settings.base_url,
        help="Override target base URL (default: https://moveon.global/BD_en).",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Ensure artifact directories exist before test collection and execution."""
    for directory in (
        settings.reports_dir,
        settings.traces_dir,
        settings.screenshots_dir,
        settings.logs_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)


@pytest.fixture(scope="session")
def target_base_url(request: pytest.FixtureRequest) -> str:
    """Resolved base URL for the test session."""
    return str(request.config.getoption("--target-url")).rstrip("/")


@pytest.fixture(scope="session")
def browser_name_selected(request: pytest.FixtureRequest) -> str:
    """Resolved browser engine name for the test session."""
    return str(request.config.getoption("--browser-name")).lower()


@pytest.fixture(scope="session")
def playwright_instance() -> Generator[Playwright, None, None]:
    """Session-scoped Playwright driver instance."""
    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope="session")
def browser(
    playwright_instance: Playwright,
    browser_name_selected: str,
    request: pytest.FixtureRequest,
) -> Generator[Browser, None, None]:
    """Session-scoped Playwright Browser supporting Chromium, Firefox, and WebKit."""
    headed = bool(request.config.getoption("--headed"))
    slow_mo = int(request.config.getoption("--slow-mo"))
    launcher = getattr(playwright_instance, browser_name_selected)

    logger.info(
        "Launching %s (headless=%s, slow_mo=%dms)",
        browser_name_selected,
        not headed,
        slow_mo,
    )
    launched_browser = launcher.launch(headless=not headed, slow_mo=slow_mo)
    yield launched_browser
    launched_browser.close()
    logger.info("Closed browser: %s", browser_name_selected)


@pytest.fixture(scope="function")
def context(
    browser: Browser,
    request: pytest.FixtureRequest,
) -> Generator[BrowserContext, None, None]:
    """Function-scoped isolated BrowserContext with optional trace recording on failure."""
    ctx = browser.new_context(
        viewport={
            "width": settings.viewport_width,
            "height": settings.viewport_height,
        },
        ignore_https_errors=False,
    )
    ctx.set_default_timeout(settings.default_timeout)
    ctx.set_default_navigation_timeout(settings.navigation_timeout)

    if settings.capture_trace_on_failure:
        ctx.tracing.start(screenshots=True, snapshots=True, sources=True)

    yield ctx

    failed = hasattr(request.node, "rep_call") and request.node.rep_call.failed
    if settings.capture_trace_on_failure:
        if failed:
            trace_path = settings.traces_dir / f"{request.node.name}_trace.zip"
            ctx.tracing.stop(path=str(trace_path))
            logger.info("Saved failure trace: %s", trace_path)
            if trace_path.exists():
                allure.attach.file(
                    str(trace_path),
                    name=f"{request.node.name} - Playwright Trace",
                    extension="zip",
                )
        else:
            ctx.tracing.stop()

    ctx.close()


@pytest.fixture(scope="function")
def page(
    context: BrowserContext,
    request: pytest.FixtureRequest,
) -> Generator[Page, None, None]:
    """Function-scoped Playwright Page with automatic failure screenshot capture."""
    new_page = context.new_page()
    yield new_page

    failed = hasattr(request.node, "rep_call") and request.node.rep_call.failed
    if failed and settings.capture_screenshot_on_failure:
        screenshot_path = capture_screenshot(
            page=new_page,
            test_name=request.node.name,
            label="failure",
        )
        if screenshot_path:
            request.node.failure_screenshot = screenshot_path


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """Store execution outcome on item and embed failure screenshots into pytest-html."""
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)

    if report.when == "teardown":
        screenshot_path: Path | None = getattr(item, "failure_screenshot", None)
        if screenshot_path and screenshot_path.exists():
            pytest_html = item.config.pluginmanager.getplugin("html")
            if pytest_html is not None:
                encoded = base64.b64encode(screenshot_path.read_bytes()).decode("ascii")
                extra = getattr(report, "extras", [])
                extra.append(
                    pytest_html.extras.image(
                        encoded,
                        name="Failure Screenshot",
                        mime_type="image/png",
                    )
                )
                report.extras = extra
