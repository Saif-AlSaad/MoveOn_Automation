"""Page Object for MoveOn Sign In and Password Recovery (Ory Kratos auth flows)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class LoginPage(BasePage):
    """Encapsulates Sign In (/auth/login) and Password Recovery (/auth/recovery)."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.url = settings.login_url
        self.recovery_url = settings.recovery_url

        # Auth Tabs
        self.email_tab: Locator = page.get_by_text("Email Address", exact=True).first
        self.phone_tab: Locator = page.get_by_text("Phone Number", exact=True).first

        # Sign In Form Controls
        self.email_input: Locator = page.get_by_placeholder("Enter your email")
        self.phone_input: Locator = page.locator("input[type='tel'], input[value^='+880']").first
        self.password_input: Locator = page.locator("input[name='password'], input[type='password']").first
        self.remember_me_checkbox: Locator = page.get_by_label(re.compile(r"Remember me", re.I)).or_(
            page.locator("input[type='checkbox']").first
        )
        self.sign_in_button: Locator = page.get_by_role("button", name=re.compile(r"^Sign in$", re.I))
        self.forgot_password_link: Locator = page.get_by_role(
            "link", name=re.compile(r"Forgot password\??", re.I)
        ).first
        self.sign_up_link: Locator = page.get_by_role("link", name=re.compile(r"Sign up", re.I)).first

        # OAuth Buttons
        self.google_oauth_btn: Locator = (
            page.get_by_role("button", name=re.compile(r"Sign in with google", re.I))
            .or_(page.get_by_text(re.compile(r"Sign in with google", re.I)))
            .first
        )
        self.facebook_oauth_btn: Locator = (
            page.get_by_role("button", name=re.compile(r"Sign in with facebook", re.I))
            .or_(page.get_by_text(re.compile(r"Sign in with facebook", re.I)))
            .first
        )

        # Password Recovery Controls
        self.recovery_email_input: Locator = page.get_by_placeholder("Enter your email")
        self.recovery_continue_btn: Locator = page.get_by_role(
            "button", name=re.compile(r"^Continue$", re.I)
        )
        self.recovery_go_back_btn: Locator = page.get_by_role(
            "button", name=re.compile(r"Go Back", re.I)
        ).or_(page.get_by_role("link", name=re.compile(r"Go Back", re.I))).first

    def open(self) -> LoginPage:
        self.navigate(self.url)
        return self

    def open_recovery(self) -> LoginPage:
        self.navigate(self.recovery_url)
        return self

    def switch_to_phone_tab(self) -> None:
        self.phone_tab.click()

    def switch_to_email_tab(self) -> None:
        self.email_tab.click()

    def submit_empty(self) -> None:
        self.sign_in_button.click()

    def login_with_email(self, email: str, password: str) -> None:
        self.logger.info("Attempting email login for: %s", email)
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.sign_in_button.click()

    def submit_recovery(self, email: str = "") -> None:
        if email:
            self.recovery_email_input.fill(email)
        self.recovery_continue_btn.click()

    def get_password_input_type(self) -> str | None:
        return self.password_input.get_attribute("type")
