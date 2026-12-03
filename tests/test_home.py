"""Homepage module test suite for https://moveon.global/BD_en."""

from __future__ import annotations

import re

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.home_page import HomePage
from utils.data_loader import load_json_data

SEARCH_DATA = load_json_data("search_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Homepage")
class TestHomePage:
    """Automated tests covering MoveOn Bangladesh homepage loading, UI, and sections."""

    @pytest.mark.smoke
    @pytest.mark.home
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.BLOCKER)
    @allure.title("TC_HOME_001 - Homepage loads successfully with brand title and core header")
    def test_tc_home_001_homepage_loading(self, page: Page) -> None:
        home = HomePage(page).open(dismiss_modal=True)

        expect(page).to_have_url(re.compile(r"moveon\.global/BD_en"))
        expect(page).to_have_title(re.compile(r"MoveOn", re.I))
        home.assert_visible(home.search_input)
        home.assert_visible(home.sign_in_register_trigger)

    @pytest.mark.functional
    @pytest.mark.home
    @pytest.mark.ui
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_HOME_002 - First-visit user-type modal offers Business and Personal selection")
    def test_tc_home_002_user_type_modal_dismissal(self, page: Page) -> None:
        home = HomePage(page).open(dismiss_modal=False)

        if home.personal_user_btn.is_visible(timeout=4000):
            home.assert_visible(home.business_user_btn)
            home.personal_user_btn.click()
            expect(home.personal_user_btn).to_be_hidden()

        home.assert_visible(home.top_categories_heading)

    @pytest.mark.smoke
    @pytest.mark.home
    @pytest.mark.ui
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_HOME_003 - Core homepage sections (Top Categories, Our Expertise, Global Shipping) are visible")
    def test_tc_home_003_core_sections_visible(self, page: Page) -> None:
        home = HomePage(page).open()

        home.assert_visible(home.top_categories_heading)
        home.assert_visible(home.our_expertise_heading)
        home.global_shipping_heading.scroll_into_view_if_needed()
        home.assert_visible(home.global_shipping_heading)

        for card_name in SEARCH_DATA["expertise_cards"]:
            home.assert_text_visible(card_name)

    @pytest.mark.functional
    @pytest.mark.home
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_HOME_004 - Product Hive category tabs switch displayed product listings")
    def test_tc_home_004_product_hive_tabs(self, page: Page) -> None:
        home = HomePage(page).open()

        for tab_name in SEARCH_DATA["hive_tabs"]:
            home.select_product_hive_tab(tab_name)
            home.assert_text_visible(tab_name, exact=True)

    @pytest.mark.ui
    @pytest.mark.home
    @pytest.mark.regression
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("TC_HOME_005 - Inline Homepage RFQ widget displays unit options and upload rules")
    def test_tc_home_005_inline_rfq_widget_visibility(self, page: Page) -> None:
        home = HomePage(page).open()

        home.inline_rfq_heading.scroll_into_view_if_needed()
        home.assert_visible(home.inline_rfq_heading)
        home.assert_text_visible("Get Quotation Now")
        home.assert_text_visible("Max 3 files, 20 MB each")

    @pytest.mark.ui
    @pytest.mark.home
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_HOME_006 - Homepage renders cleanly on mobile viewport without horizontal overflow")
    def test_tc_home_006_responsive_mobile_layout(self, page: Page) -> None:
        page.set_viewport_size({"width": 390, "height": 844})
        home = HomePage(page).open()

        expect(page).to_have_url(re.compile(r"moveon\.global/BD_en"))
        assert not home.has_horizontal_overflow(), "Detected horizontal overflow on 390px mobile viewport"
