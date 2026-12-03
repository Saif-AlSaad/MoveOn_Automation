"""Shipping Cost Calculator test suite (/BD_en/cost-calculation)."""

from __future__ import annotations

import allure
import pytest
from playwright.sync_api import Page, expect

from pages.cost_calculator_page import CostCalculatorPage
from utils.data_loader import load_json_data

CALC_DATA = load_json_data("calculator_data.json")


@allure.epic("MoveOn Global Web Platform")
@allure.feature("Shipping Cost Calculator")
class TestCostCalculator:
    """Automated tests for the publicly accessible Shipping Cost Calculator."""

    @pytest.mark.smoke
    @pytest.mark.calculator
    @pytest.mark.ui
    @pytest.mark.cross_browser
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_CALC_001 - Cost Calculator page loads publicly with Order Type, Weight, and CBM controls")
    def test_tc_calc_001_calculator_loads_publicly(self, page: Page) -> None:
        calc = CostCalculatorPage(page).open()

        calc.wait_for_url_contains("/BD_en/cost-calculation")
        calc.assert_visible(calc.buy_and_ship_radio)
        calc.assert_visible(calc.only_ship_radio)
        calc.assert_visible(calc.product_category_trigger)
        calc.assert_visible(calc.weight_input)
        calc.assert_visible(calc.get_shipping_rate_btn)

    @pytest.mark.smoke
    @pytest.mark.calculator
    @pytest.mark.negative
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.title("TC_CALC_002 - Clicking Get Shipping Rate with empty required fields shows validation messages")
    def test_tc_calc_002_empty_required_field_validation(self, page: Page) -> None:
        calc = CostCalculatorPage(page).open()
        calc.click_get_shipping_rate()

        expect(calc.required_errors.first).to_be_visible()
        assert calc.required_errors.count() >= 2

    @pytest.mark.functional
    @pytest.mark.calculator
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CALC_003 - Order Type radio switches between Buy And Ship For Me and Only Ship For Me")
    def test_tc_calc_003_order_type_toggle(self, page: Page) -> None:
        calc = CostCalculatorPage(page).open()

        for order_type in CALC_DATA["order_types"]:
            calc.select_order_type(order_type)
            calc.assert_text_visible(order_type)

    @pytest.mark.functional
    @pytest.mark.calculator
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CALC_004 - Contains options (Regular, Battery, Liquid, Chemical, Copy) are selectable")
    def test_tc_calc_004_contains_options_selectable(self, page: Page) -> None:
        calc = CostCalculatorPage(page).open()

        for option in CALC_DATA["contains_options"]:
            calc.select_contains_option(option)
            calc.assert_contains_selected(option)

    @pytest.mark.negative
    @pytest.mark.calculator
    @pytest.mark.regression
    @allure.severity(allure.severity_level.NORMAL)
    @allure.title("TC_CALC_005 - Boundary weight input (0 kg) without Product Category prevents rate calculation")
    def test_tc_calc_005_zero_weight_boundary_validation(self, page: Page) -> None:
        calc = CostCalculatorPage(page).open()
        dims = CALC_DATA["sample_dimensions_cm"]
        calc.set_weight(CALC_DATA["boundary_weights"]["zero"])
        calc.set_dimensions(dims["length"], dims["width"], dims["height"])
        calc.click_get_shipping_rate()

        expect(calc.required_errors.first).to_be_visible()
