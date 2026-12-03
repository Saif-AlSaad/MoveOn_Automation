"""BasePage providing shared Playwright browser operations for all Page Objects."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from utils.logger import get_logger


class BasePage:
    """Shared base class for all MoveOn Page Objects."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.logger = get_logger(self.__class__.__name__)

    @property
    def current_url(self) -> str:
        return self.page.url

    @property
    def title(self) -> str:
        return self.page.title()

    def navigate(self, url: str, wait_until: str = "domcontentloaded") -> None:
        """Navigate to a target URL and wait for the specified load state."""
        self.logger.info("Navigating to %s", url)
        self.page.goto(url, wait_until=wait_until, timeout=settings.navigation_timeout)

    def dismiss_user_type_modal_if_present(self, prefer_business: bool = False) -> bool:
        """Dismiss the first-visit Business/Personal user selection modal if shown."""
        button_name = "Continue as Business" if prefer_business else "Continue as Personal"
        modal_btn = self.page.get_by_role("button", name=button_name)
        try:
            modal_btn.wait_for(state="visible", timeout=5000)
            modal_btn.click()
            self.logger.info("Dismissed user-type modal via '%s'", button_name)
            return True
        except Exception:
            return False

    def dismiss_app_banner_if_present(self) -> bool:
        """Close the top mobile-app promo banner if visible."""
        close_btn = self.page.get_by_role("button", name=re.compile(r"×|close", re.I)).first
        try:
            if close_btn.is_visible(timeout=2000):
                close_btn.click()
                return True
        except Exception:
            pass
        return False

    def reload(self, wait_until: str = "domcontentloaded") -> None:
        self.logger.info("Reloading page: %s", self.page.url)
        self.page.reload(wait_until=wait_until)

    def go_back(self, wait_until: str = "domcontentloaded") -> None:
        self.logger.info("Navigating browser back from %s", self.page.url)
        self.page.go_back(wait_until=wait_until)

    def go_forward(self, wait_until: str = "domcontentloaded") -> None:
        self.logger.info("Navigating browser forward from %s", self.page.url)
        self.page.go_forward(wait_until=wait_until)

    def wait_for_url_contains(self, fragment: str, timeout: int | None = None) -> None:
        pattern = re.compile(re.escape(fragment))
        expect(self.page).to_have_url(pattern, timeout=timeout or settings.navigation_timeout)

    def visible(self, locator: Locator) -> Locator:
        """Scope a locator to the first currently visible matching element."""
        return locator.and_(self.page.locator(":visible")).first

    def assert_visible(self, locator: Locator, timeout: int | None = None) -> None:
        expect(locator).to_be_visible(timeout=timeout or settings.default_timeout)

    def assert_text_visible(self, text: str, exact: bool = False) -> None:
        visible_match = self.visible(self.page.get_by_text(text, exact=exact))
        expect(visible_match).to_be_visible(timeout=settings.default_timeout)

    def scroll_to_bottom(self) -> None:
        self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

    def has_horizontal_overflow(self) -> bool:
        """Return True if document scrollWidth exceeds viewport innerWidth."""
        return bool(
            self.page.evaluate(
                "() => document.documentElement.scrollWidth > window.innerWidth + 2"
            )
        )
