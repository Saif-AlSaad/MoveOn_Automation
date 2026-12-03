"""User Registration validation and UI test suite (/auth/registration)."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.registration_page import RegistrationPage
from utils.data_loader import load_json_data

AUTH_DATA = load_json_data("auth_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Authentication - Registration")
class TestRegistration:
    """Automated negative, boundary, and UI tests for MoveOn Registration (no live account creation)."""

    @pytest.mark.smoke
    @pytest.mark.registration
    @pytest.mark.negative
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_REG_001 - Empty registration submission displays Name, Email, and Password required errors")
    def test_tc_reg_001_empty_registration_validation(self, page: Page) -> None:
        reg_page = RegistrationPage(page).open()
        reg_page.submit_empty()

        reg_page.assert_text_visible(AUTH_DATA["expected_validation"]["reg_name_missing"])
        reg_page.assert_text_visible(AUTH_DATA["expected_validation"]["reg_email_missing"])
        reg_page.assert_text_visible(AUTH_DATA["expected_validation"]["reg_password_missing"])

    @pytest.mark.negative
    @pytest.mark.registration
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_REG_002 - Mismatched Password and Confirm Password blocks registration")
    def test_tc_reg_002_password_mismatch_validation(self, page: Page) -> None:
        reg_page = RegistrationPage(page).open()
        data = AUTH_DATA["registration_mismatched_passwords"]
        reg_page.submit_form(
            full_name=data["full_name"],
            email=data["email"],
            password=data["password"],
            confirm_password=data["confirm_password"],
        )

        expect(page).to_have_url(re.compile(r"moveon\.global/auth/registration"))

    @pytest.mark.negative
    @pytest.mark.registration
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_REG_003 - Malformed email address fails registration validation")
    def test_tc_reg_003_invalid_email_format(self, page: Page) -> None:
        reg_page = RegistrationPage(page).open()
        data = AUTH_DATA["registration_mismatched_passwords"]
        reg_page.submit_form(
            full_name=data["full_name"],
            email=AUTH_DATA["malformed_email"],
            password=data["password"],
            confirm_password=data["password"],
        )

        expect(page).to_have_url(re.compile(r"moveon\.global/auth/registration"))

    @pytest.mark.ui
    @pytest.mark.registration
    @pytest.mark.regression
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("TC_REG_004 - Registration page exposes OAuth options, password rules toggle, and Sign in link")
    def test_tc_reg_004_registration_ui_and_signin_link(self, page: Page) -> None:
        reg_page = RegistrationPage(page).open()

        reg_page.assert_visible(reg_page.google_signup_btn)
        reg_page.assert_visible(reg_page.facebook_signup_btn)
        reg_page.assert_visible(reg_page.password_rules_toggle)
        reg_page.sign_in_link.click()
        reg_page.wait_for_url_contains("/auth/login")
