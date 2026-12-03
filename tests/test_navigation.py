"""Navigation, header dropdowns, region selector, and footer test suite."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.home_page import HomePage
from utils.data_loader import load_json_data

SEARCH_DATA = load_json_data("search_data.json")
CONTACT_DATA = load_json_data("contact_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Navigation & Footer")
class TestNavigation:
    """Automated tests covering global navigation menus, region popover, and footer links."""

    @pytest.mark.smoke
    @pytest.mark.navigation
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_NAV_001 - Categories mega-menu opens and displays top-level categories")
    def test_tc_nav_001_categories_mega_menu(self, page: Page) -> None:
        home = HomePage(page).open()
        home.open_categories_menu()

        home.assert_text_visible("Fashion & Personal Style")
        home.assert_text_visible("Home & Lifestyle")
        home.assert_text_visible("Electrical & Electronics")

    @pytest.mark.smoke
    @pytest.mark.navigation
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_NAV_002 - Services dropdown lists MoveOn core and associate services")
    def test_tc_nav_002_services_dropdown(self, page: Page) -> None:
        home = HomePage(page).open()
        home.open_services_menu()

        for service_name in SEARCH_DATA["services_menu_items"]:
            home.assert_text_visible(service_name)

    @pytest.mark.functional
    @pytest.mark.navigation
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_NAV_003 - Ship To and Language popover opens from EN/BDT header badge")
    def test_tc_nav_003_region_language_popover(self, page: Page) -> None:
        home = HomePage(page).open()
        home.open_region_popover()

        home.assert_text_visible("Ship to")
        home.assert_text_visible("Language")
        expect(page.get_by_role("button", name="Save")).to_be_visible()

    @pytest.mark.functional
    @pytest.mark.navigation
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_NAV_004 - Header Support link navigates to Contact Us and browser back returns to Homepage")
    def test_tc_nav_004_header_support_and_browser_history(self, page: Page) -> None:
        home = HomePage(page).open()
        home.support_link.click()

        home.wait_for_url_contains("/BD_en/contact-us")
        home.go_back()
        home.wait_for_url_contains("/BD_en")
        home.reload()
        expect(page).to_have_url(re.compile(r"moveon\.global/BD_en"))

    @pytest.mark.ui
    @pytest.mark.navigation
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_NAV_005 - Footer displays legal links, service links, and verified Dhaka contact details")
    def test_tc_nav_005_footer_links_and_contact_info(self, page: Page) -> None:
        home = HomePage(page).open()
        home.scroll_to_bottom()

        home.assert_visible(home.footer)
        home.assert_visible(home.footer_contact_us_link)
        home.assert_visible(home.footer_terms_link)
        home.assert_visible(home.footer_privacy_link)
        home.assert_text_visible(CONTACT_DATA["support_expected"]["email"])
        home.assert_text_visible(CONTACT_DATA["support_expected"]["phone"])
        home.assert_text_visible(CONTACT_DATA["support_expected"]["address_fragment"])
