"""Auth-gated service access control tests (Ship for Me & Request for Quotation)."""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page

from pages.gated_services_page import GatedServicesPage
from utils.test_helpers import get_query_param


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Auth-Gated Services (Ship for Me & RFQ)")
class TestGatedServices:
    """Automated tests verifying public landing pages and unauthenticated login redirections."""

    @pytest.mark.smoke
    @pytest.mark.gated_services
    @pytest.mark.functional
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_SHIP_001 - Ship for Me landing page loads publicly and displays Let's Ship Now CTA")
    def test_tc_ship_001_ship_for_me_landing_public(self, page: Page) -> None:
        gated = GatedServicesPage(page).open_ship_for_me_landing()

        gated.wait_for_url_contains("/BD_en/ship-for-me-request")
        gated.assert_visible(gated.lets_ship_now_btn)

    @pytest.mark.functional
    @pytest.mark.gated_services
    @pytest.mark.regression
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_SHIP_002 - Clicking Let's Ship Now unauthenticated redirects to login with return_to")
    def test_tc_ship_002_ship_for_me_redirects_to_login(self, page: Page) -> None:
        gated = GatedServicesPage(page).open_ship_for_me_landing()
        gated.click_lets_ship_now()

        gated.wait_for_url_contains("/auth/login")
        return_to = get_query_param(page.url, "return_to") or ""
        assert "ship-for-me" in return_to

    @pytest.mark.negative
    @pytest.mark.gated_services
    @pytest.mark.regression
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_SHIP_003 - Direct access to /BD_en/ship-for-me without session redirects to login")
    def test_tc_ship_003_direct_ship_for_me_form_gated(self, page: Page) -> None:
        gated = GatedServicesPage(page).open_ship_for_me_form_direct()

        gated.wait_for_url_contains("/auth/login")

    @pytest.mark.smoke
    @pytest.mark.gated_services
    @pytest.mark.negative
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_RFQ_001 - Direct access to /BD_en/request-for-quotation unauthenticated redirects to login")
    def test_tc_rfq_001_rfq_redirects_to_login(self, page: Page) -> None:
        gated = GatedServicesPage(page).open_rfq_direct()

        gated.wait_for_url_contains("/auth/login")
        return_to = get_query_param(page.url, "return_to") or ""
        assert "request-for-quotation" in return_to
