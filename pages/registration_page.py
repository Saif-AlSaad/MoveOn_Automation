"""Page Object for MoveOn User Registration (/auth/registration)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class RegistrationPage(BasePage):
    """Encapsulates the public MoveOn Registration page."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.url = settings.registration_url

        # Form Fields
        self.full_name_input: Locator = page.get_by_placeholder("Enter your name")
        self.email_input: Locator = page.get_by_placeholder("Enter your email")
        self.password_inputs: Locator = page.locator("input[type='password']:visible")
        self.password_input: Locator = self.password_inputs.nth(0)
        self.confirm_password_input: Locator = self.password_inputs.nth(1)

        # Controls & Links
        self.password_rules_toggle: Locator = page.get_by_text("Show", exact=True).first
        self.sign_up_button: Locator = page.get_by_role(
            "button", name=re.compile(r"^Sign up$", re.I)
        )
        self.sign_in_link: Locator = page.get_by_role("link", name=re.compile(r"Sign in", re.I)).first

        # OAuth Buttons
        self.google_signup_btn: Locator = page.get_by_text(
            re.compile(r"Sign up with google", re.I)
        ).first
        self.facebook_signup_btn: Locator = page.get_by_text(
            re.compile(r"Sign up with facebook", re.I)
        ).first

    def open(self) -> RegistrationPage:
        self.navigate(self.url)
        return self

    def submit_empty(self) -> None:
        self.sign_up_button.click()

    def fill_registration_form(
        self,
        full_name: str,
        email: str,
        password: str,
        confirm_password: str,
    ) -> None:
        self.full_name_input.fill(full_name)
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.confirm_password_input.fill(confirm_password)

    def submit_form(
        self,
        full_name: str,
        email: str,
        password: str,
        confirm_password: str,
    ) -> None:
        self.fill_registration_form(full_name, email, password, confirm_password)
        self.sign_up_button.click()
