"""Support (/BD_en/contact-us) and Talk to the Expert (/BD_en/talk-to-expert) test suite."""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.contact_page import ContactPage
from utils.data_loader import load_json_data

CONTACT_DATA = load_json_data("contact_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Contact & Support")
class TestContactAndSupport:
    """Automated tests for Support info page and Talk to the Expert validation (no live submission)."""

    @pytest.mark.smoke
    @pytest.mark.contact
    @pytest.mark.ui
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CONT_001 - Support page displays Email Us, Help Center, and Call Us contact cards")
    def test_tc_cont_001_support_page_contact_cards(self, page: Page) -> None:
        contact = ContactPage(page).open_support()

        contact.wait_for_url_contains("/BD_en/contact-us")
        contact.assert_visible(contact.email_us_card)
        contact.assert_visible(contact.support_email_text)
        contact.assert_visible(contact.support_phone_text)
        contact.assert_visible(contact.help_center_cta)

    @pytest.mark.smoke
    @pytest.mark.contact
    @pytest.mark.negative
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_CONT_002 - Talk to the Expert empty submission triggers required and privacy policy errors")
    def test_tc_cont_002_talk_to_expert_empty_validation(self, page: Page) -> None:
        contact = ContactPage(page).open_talk_to_expert()
        contact.submit_empty_expert_form()

        expect(contact.required_errors.first).to_be_visible()
        assert contact.required_errors.count() >= 4
        contact.assert_visible(contact.privacy_error)

    @pytest.mark.negative
    @pytest.mark.contact
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CONT_003 - Talk to the Expert rejects submission when Privacy Policy checkbox is unchecked")
    def test_tc_cont_003_talk_to_expert_privacy_required(self, page: Page) -> None:
        contact = ContactPage(page).open_talk_to_expert()
        form_data = CONTACT_DATA["expert_form_negative"]
        contact.fill_expert_form(
            full_name=form_data["full_name"],
            email=form_data["valid_email"],
            phone=form_data["phone"],
            reason=form_data["reason"],
            message=form_data["message"],
            agree_privacy=False,
        )
        contact.send_message_btn.click()

        contact.assert_visible(contact.privacy_error)

    @pytest.mark.negative
    @pytest.mark.contact
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CONT_004 - Talk to the Expert rejects invalid email format without submitting")
    def test_tc_cont_004_talk_to_expert_invalid_email(self, page: Page) -> None:
        contact = ContactPage(page).open_talk_to_expert()
        form_data = CONTACT_DATA["expert_form_negative"]
        contact.fill_expert_form(
            full_name=form_data["full_name"],
            email=form_data["invalid_email"],
            phone=form_data["phone"],
            reason=form_data["reason"],
            message=form_data["message"],
            agree_privacy=False,
        )
        contact.send_message_btn.click()

        contact.wait_for_url_contains("/BD_en/talk-to-expert")
        contact.assert_visible(contact.privacy_error)
