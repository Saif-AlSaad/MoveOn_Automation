"""Page Object for the public MoveOn Shipping Cost Calculator (/BD_en/cost-calculation)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from config.settings import settings
from pages.base_page import BasePage


class CostCalculatorPage(BasePage):
    """Encapsulates the Shipping Cost Calculator form and validation behaviors."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.url = settings.cost_calculator_url

        # Order Type Radio Options
        self.buy_and_ship_radio: Locator = page.get_by_text(
            "Buy And Ship For Me", exact=False
        ).first
        self.only_ship_radio: Locator = page.get_by_text("Only Ship For Me", exact=False).first

        # Core Inputs
        self.product_category_trigger: Locator = page.get_by_placeholder(
            "Select your product category", exact=False
        ).first
        self.contains_combobox: Locator = page.locator("button[role='combobox']").filter(
            has_text=re.compile(r"(Regular|Battery|Liquid|Chemical|Copy)", re.I)
        ).first
        self.postal_code_input: Locator = page.get_by_placeholder(
            re.compile(r"Postal code / Zip code", re.I)
        ).first
        self.weight_input: Locator = page.get_by_placeholder("0").first
        self.length_input: Locator = page.get_by_placeholder("Length").first
        self.width_input: Locator = page.get_by_placeholder("Width").first
        self.height_input: Locator = page.get_by_placeholder("Height").first

        # Action Button & Validation
        self.get_shipping_rate_btn: Locator = page.get_by_role(
            "button", name=re.compile(r"Get Shipping Rate", re.I)
        )
        self.required_errors: Locator = page.get_by_text("This field is required", exact=False)

    def open(self, dismiss_modal: bool = True) -> CostCalculatorPage:
        self.navigate(self.url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def select_order_type(self, order_type: str) -> None:
        self.page.get_by_text(order_type, exact=False).first.click()

    def select_contains_option(self, option: str) -> None:
        self.contains_combobox.click()
        self.page.get_by_role(
            "option", name=re.compile(rf"^{re.escape(option)}$", re.I)
        ).click()

    def assert_contains_selected(self, option: str) -> None:
        expect(self.contains_combobox).to_have_text(
            re.compile(rf"^{re.escape(option)}$", re.I),
            timeout=settings.default_timeout,
        )

    def set_weight(self, weight: str) -> None:
        self.weight_input.fill(weight)

    def set_dimensions(self, length: str, width: str, height: str) -> None:
        self.length_input.fill(length)
        self.width_input.fill(width)
        self.height_input.fill(height)

    def click_get_shipping_rate(self) -> None:
        self.get_shipping_rate_btn.click()
