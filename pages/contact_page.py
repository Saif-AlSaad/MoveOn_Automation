"""Page Object for MoveOn Support (/BD_en/contact-us) and Talk to the Expert (/BD_en/talk-to-expert)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class ContactPage(BasePage):
    """Encapsulates the Support info page and Talk to the Expert inquiry form."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.contact_us_url = settings.contact_us_url
        self.talk_to_expert_url = settings.talk_to_expert_url

        # Support Page Cards
        self.email_us_card: Locator = page.get_by_text("Email Us", exact=False).first
        self.support_email_text: Locator = page.get_by_text("support@moveon.com.bd", exact=False).first
        self.support_phone_text: Locator = page.get_by_text("+8809666786000", exact=False).first
        self.help_center_cta: Locator = page.get_by_text("Explore Help Center", exact=False).first

        # Talk to the Expert Form Controls
        self.full_name_input: Locator = page.get_by_placeholder("First name").first
        self.email_input: Locator = page.get_by_placeholder("Email").first
        self.phone_input: Locator = page.get_by_placeholder("Enter a phone number").first
        self.reason_dropdown: Locator = page.get_by_text("Select a reason", exact=False).first
        self.message_textarea: Locator = page.get_by_placeholder("Leave us a message...").first
        self.privacy_checkbox: Locator = page.locator("input[type='checkbox']").first
        self.send_message_btn: Locator = page.get_by_role(
            "button", name=re.compile(r"Send Message", re.I)
        )

        # Validation Messages
        self.required_errors: Locator = page.get_by_text("This field is required", exact=False)
        self.privacy_error: Locator = page.get_by_text(
            "You must agree to our Privacy Policy.", exact=False
        )

    def open_support(self, dismiss_modal: bool = True) -> ContactPage:
        self.navigate(self.contact_us_url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def open_talk_to_expert(self, dismiss_modal: bool = True) -> ContactPage:
        self.navigate(self.talk_to_expert_url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def submit_empty_expert_form(self) -> None:
        self.send_message_btn.click()

    def fill_expert_form(
        self,
        full_name: str,
        email: str,
        phone: str,
        message: str,
        reason: str | None = None,
        agree_privacy: bool = False,
    ) -> None:
        """Populate Talk to the Expert fields without submitting real customer tickets."""
        self.full_name_input.fill(full_name)
        self.email_input.fill(email)
        self.phone_input.fill(phone)
        if reason:
            self.reason_dropdown.click()
            self.page.get_by_text(reason, exact=False).first.click()
        self.message_textarea.fill(message)
        if agree_privacy:
            self.privacy_checkbox.check()
