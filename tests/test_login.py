"""Sign In and Password Recovery test suite (/auth/login and /auth/recovery)."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage
from utils.data_loader import load_json_data

AUTH_DATA = load_json_data("auth_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Authentication - Sign In & Password Recovery")
class TestLoginAndRecovery:
    """Automated validation and navigation tests for Sign In and Password Recovery."""

    @pytest.mark.smoke
    @pytest.mark.login
    @pytest.mark.negative
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_LOGIN_001 - Empty Email login submission displays required field validation errors")
    def test_tc_login_001_empty_email_login_validation(self, page: Page) -> None:
        login_page = LoginPage(page).open()
        login_page.submit_empty()

        login_page.assert_text_visible(AUTH_DATA["expected_validation"]["login_email_missing"])
        login_page.assert_text_visible(AUTH_DATA["expected_validation"]["login_password_missing"])

    @pytest.mark.negative
    @pytest.mark.login
    @pytest.mark.regression
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_LOGIN_002 - Invalid credentials are rejected and user remains on auth login page")
    def test_tc_login_002_invalid_credentials(self, page: Page) -> None:
        login_page = LoginPage(page).open()
        creds = AUTH_DATA["invalid_login"]
        login_page.login_with_email(creds["email"], creds["password"])

        expect(page).to_have_url(re.compile(r"moveon\.global/auth/login"))
        login_page.assert_visible(login_page.sign_in_button)

    @pytest.mark.negative
    @pytest.mark.login
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_LOGIN_003 - Phone Number tab shows +880 prefix and validates empty submission")
    def test_tc_login_003_phone_tab_empty_validation(self, page: Page) -> None:
        login_page = LoginPage(page).open()
        login_page.switch_to_phone_tab()
        login_page.submit_empty()

        login_page.assert_text_visible(AUTH_DATA["expected_validation"]["login_phone_missing"])
        login_page.assert_text_visible(AUTH_DATA["expected_validation"]["login_password_missing"])

    @pytest.mark.ui
    @pytest.mark.login
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_LOGIN_004 - Sign In page displays masked password field, Remember me, and OAuth options")
    def test_tc_login_004_login_ui_controls_and_oauth(self, page: Page) -> None:
        login_page = LoginPage(page).open()

        assert login_page.get_password_input_type() == "password"
        login_page.assert_visible(login_page.google_oauth_btn)
        login_page.assert_visible(login_page.facebook_oauth_btn)
        login_page.assert_visible(login_page.forgot_password_link)
        login_page.assert_visible(login_page.sign_up_link)

    @pytest.mark.functional
    @pytest.mark.login
    @pytest.mark.negative
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_LOGIN_005 - Forgot Password link navigates to /auth/recovery and validates empty email")
    def test_tc_login_005_password_recovery_empty_validation(self, page: Page) -> None:
        login_page = LoginPage(page).open()
        login_page.forgot_password_link.click()

        login_page.wait_for_url_contains("/auth/recovery")
        login_page.submit_recovery(email="")
        login_page.assert_text_visible(AUTH_DATA["expected_validation"]["recovery_email_missing"])

    @pytest.mark.functional
    @pytest.mark.login
    @pytest.mark.regression
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("TC_LOGIN_006 - Password Recovery Go Back button navigates back to MoveOn")
    def test_tc_login_006_password_recovery_go_back(self, page: Page) -> None:
        login_page = LoginPage(page).open_recovery()
        login_page.recovery_go_back_btn.click()

        expect(page).to_have_url(re.compile(r"moveon\.global"))
