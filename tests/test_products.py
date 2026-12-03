"""Product Browsing, Search, Filtering, and Product Detail Page (PDP) test suite."""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.home_page import HomePage
from pages.product_page import ProductPage
from utils.data_loader import load_json_data
from utils.test_helpers import get_query_param

SEARCH_DATA = load_json_data("search_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Product Browsing & Search")
class TestProductsAndSearch:
    """Automated tests covering search, category browsing, filters, and PDP inspection."""

    @pytest.mark.smoke
    @pytest.mark.products
    @pytest.mark.functional
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_PROD_001 - Searching for a valid keyword navigates to product-list with results")
    def test_tc_prod_001_valid_keyword_search(self, page: Page) -> None:
        home = HomePage(page).open()
        keyword = SEARCH_DATA["primary_keyword"]
        home.search_products(keyword)

        product_page = ProductPage(page)
        product_page.wait_for_url_contains("/BD_en/product-list")
        assert get_query_param(page.url, "keyword") == keyword
        expect(product_page.product_links.first).to_be_visible()

    @pytest.mark.functional
    @pytest.mark.products
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_PROD_002 - Clicking a Top Category tile opens filtered product listing")
    def test_tc_prod_002_top_category_navigation(self, page: Page) -> None:
        home = HomePage(page).open()
        home.click_top_category(SEARCH_DATA["category_tile"])

        product_page = ProductPage(page)
        product_page.wait_for_url_contains("/BD_en/product-list")
        expect(product_page.product_links.first).to_be_visible()

    @pytest.mark.functional
    @pytest.mark.products
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_PROD_003 - Price range Min/Max filter and Sort controls are interactive on product list")
    def test_tc_prod_003_price_filter_and_sort_controls(self, page: Page) -> None:
        product_page = ProductPage(page).open_search_results(SEARCH_DATA["primary_keyword"])

        product_page.assert_visible(product_page.sort_by_label)
        product_page.assert_visible(product_page.best_match_control)
        price_cfg = SEARCH_DATA["price_filter"]
        product_page.apply_price_filter(price_cfg["min"], price_cfg["max"])
        product_page.wait_for_url_contains("/BD_en/product-list")

    @pytest.mark.smoke
    @pytest.mark.products
    @pytest.mark.functional
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_PROD_004 - Opening a product card loads Product Detail Page with Buy Now & Add to Cart")
    def test_tc_prod_004_product_detail_page_elements(self, page: Page) -> None:
        product_page = ProductPage(page).open_search_results(SEARCH_DATA["primary_keyword"])
        product_page.open_first_product()

        product_page.assert_visible(product_page.pdp_breadcrumb)
        product_page.assert_visible(product_page.buy_now_btn)
        product_page.assert_visible(product_page.add_to_cart_btn)
        product_page.assert_visible(product_page.delivery_summary_heading)

    @pytest.mark.negative
    @pytest.mark.products
    @pytest.mark.regression
    @allure.severity(allure.severity_level.MINOR)
    @allure.title("TC_PROD_005 - Non-existent search keyword handles empty/fallback result state gracefully")
    def test_tc_prod_005_nonexistent_keyword_search(self, page: Page) -> None:
        keyword = SEARCH_DATA["no_result_keyword"]
        product_page = ProductPage(page).open_search_results(keyword)

        product_page.wait_for_url_contains("/BD_en/product-list")
        assert get_query_param(page.url, "keyword") == keyword
        product_page.assert_text_visible(f'Results for "{keyword}"')
        expect(page.get_by_text("Something Went Wrong!", exact=False)).to_have_count(0)
        # MoveOn serves "AI Driven results" fallback cards when exact matches are absent
        has_ai_fallback = page.get_by_text("AI Driven results", exact=False).first.is_visible()
        if not has_ai_fallback:
            assert product_page.get_visible_product_count() == 0
