"""Page Object for MoveOn Product Listing, Search Filters, and Product Detail Page (PDP)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class ProductPage(BasePage):
    """Encapsulates /BD_en/product-list and /BD_en/products/<slug>/<variant>."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.list_url = settings.product_list_url

        # Listing Filters & Sorting
        self.price_min_input: Locator = page.get_by_placeholder("Min").first
        self.price_max_input: Locator = page.get_by_placeholder("Max").first
        self.price_apply_btn: Locator = page.get_by_role("button", name="Apply").first
        self.sort_by_label: Locator = page.get_by_text("Sort by:", exact=False).first
        self.best_match_control: Locator = page.get_by_text("Best Match", exact=False).first
        self.product_links: Locator = page.locator("a[href*='/BD_en/products/']")

        # Product Detail Page (PDP) Controls
        self.pdp_breadcrumb: Locator = self.visible(
            page.get_by_text("Product Details", exact=False)
        )
        self.buy_now_btn: Locator = self.visible(
            page.get_by_role("link", name=re.compile(r"Buy Now", re.I)).or_(
                page.get_by_role("button", name=re.compile(r"Buy Now", re.I))
            )
        )
        self.add_to_cart_btn: Locator = self.visible(
            page.get_by_role("button", name=re.compile(r"Add to Cart", re.I))
        )
        self.delivery_summary_heading: Locator = self.visible(
            page.get_by_text("Delivery", exact=False)
        )

    def open_catalog(self, dismiss_modal: bool = True) -> ProductPage:
        self.navigate(self.list_url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def open_search_results(self, keyword: str, dismiss_modal: bool = True) -> ProductPage:
        url = (
            f"{settings.base_url}/product-list"
            f"?region_locale=BD_en&page=1&per_page=40&keyword={keyword}&browser=true"
        )
        self.navigate(url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def apply_price_filter(self, min_price: str, max_price: str) -> None:
        self.logger.info("Applying price range filter: %s - %s BDT", min_price, max_price)
        self.price_min_input.fill(min_price)
        self.price_max_input.fill(max_price)
        self.price_apply_btn.click()

    def open_first_product(self) -> None:
        """Click the first product card link to open its Product Detail Page."""
        first_card = self.product_links.first
        first_card.wait_for(state="visible", timeout=settings.default_timeout)
        first_card.click()
        self.wait_for_url_contains("/BD_en/products/")

    def get_visible_product_count(self) -> int:
        return self.product_links.count()
