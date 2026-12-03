"""Page Object for the MoveOn Bangladesh Homepage and global Header/Footer."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class HomePage(BasePage):
    """Encapsulates MoveOn Homepage, Header, Navigation menus, and Footer."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.url = settings.base_url

        # First-visit User-Type Modal
        self.business_user_btn: Locator = page.get_by_role("button", name="Continue as Business")
        self.personal_user_btn: Locator = page.get_by_role("button", name="Continue as Personal")

        # Top Utility Bar
        self.support_link: Locator = self.visible(page.get_by_role("link", name="Support"))
        self.wishlist_link: Locator = self.visible(page.get_by_text("Wishlist", exact=True))
        self.region_currency_trigger: Locator = self.visible(
            page.get_by_text("EN/BDT", exact=False)
        )

        # Main Header Controls
        self.brand_logo: Locator = self.visible(
            page.get_by_role("link", name=re.compile(r"MoveOn", re.I))
        )
        self.categories_trigger: Locator = self.visible(
            page.get_by_text("Categories", exact=True)
        )
        self.services_trigger: Locator = self.visible(page.get_by_text("Services", exact=True))
        self.sign_in_register_trigger: Locator = self.visible(
            page.get_by_text(re.compile(r"Sign In\s*/\s*Register", re.I))
        )
        self.search_input: Locator = self.visible(page.locator("input[name='search']"))
        self.search_scope_trigger: Locator = page.locator("header").get_by_text(
            re.compile(r"^(All|China|USA|Pakistan)$")
        ).first
        self.search_submit_btn: Locator = page.locator(
            "header button[type='submit'], header button:has(svg)"
        ).last

        # Homepage Key Sections
        self.top_categories_heading: Locator = page.get_by_text("Top Categories", exact=False).first
        self.our_expertise_heading: Locator = page.get_by_text("Our Expertise", exact=False).first
        self.global_shipping_heading: Locator = page.get_by_text(
            "Global Shipping Services", exact=False
        ).first
        self.product_hive_heading: Locator = page.get_by_text(
            "Explore our MoveOn global product hive", exact=False
        ).first
        self.inline_rfq_heading: Locator = page.get_by_text(
            "Request For Quotations (RFQ)", exact=False
        ).first

        # Footer (rendered with <div> containers rather than semantic <footer>)
        self.footer: Locator = (
            page.locator("div")
            .filter(has=page.get_by_role("heading", name="Customer Services"))
            .filter(has=page.get_by_role("link", name=re.compile(r"Privacy Policy", re.I)))
            .last
        )
        self.footer_contact_us_link: Locator = self.footer.get_by_role(
            "link", name="Contact Us"
        ).first
        self.footer_terms_link: Locator = self.footer.get_by_role(
            "link", name=re.compile(r"Terms & Conditions", re.I)
        ).first
        self.footer_privacy_link: Locator = self.footer.get_by_role(
            "link", name=re.compile(r"Privacy Policy", re.I)
        ).first

    def open(self, dismiss_modal: bool = True, prefer_business: bool = False) -> HomePage:
        """Open the MoveOn BD_en homepage and optionally dismiss the first-visit modal."""
        self.navigate(self.url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present(prefer_business=prefer_business)
        return self

    def search_products(self, keyword: str) -> None:
        """Enter a keyword in the header search bar and submit."""
        self.logger.info("Searching for keyword: %s", keyword)
        self.search_input.click()
        self.search_input.fill(keyword)
        self.search_input.press("Enter")

    def _open_hover_menu(self, trigger: Locator, expected_item: Locator) -> None:
        """Hover a header trigger and fall back to click only if the menu stays closed."""
        trigger.hover()
        try:
            expected_item.wait_for(state="visible", timeout=1500)
        except Exception:
            trigger.click()

    def open_categories_menu(self) -> None:
        """Open the Categories mega-menu dropdown."""
        self._open_hover_menu(
            self.categories_trigger,
            self.visible(self.page.get_by_text("Fashion & Personal Style", exact=False)),
        )

    def open_services_menu(self) -> None:
        """Open the Services dropdown in the main header."""
        self._open_hover_menu(
            self.services_trigger,
            self.visible(self.page.get_by_text("Cost Calculator", exact=False)),
        )

    def open_auth_dropdown(self) -> None:
        """Open the Sign In / Register dropdown in the main header."""
        self._open_hover_menu(
            self.sign_in_register_trigger,
            self.visible(self.page.get_by_role("link", name=re.compile(r"Registration", re.I))),
        )

    def go_to_sign_in_via_header(self) -> None:
        """Open auth dropdown and click Sign in."""
        self.open_auth_dropdown()
        sign_in_btn = self.page.get_by_role("link", name=re.compile(r"^Sign in$", re.I)).or_(
            self.page.get_by_role("button", name=re.compile(r"^Sign in$", re.I))
        ).first
        sign_in_btn.click()

    def go_to_registration_via_header(self) -> None:
        """Open auth dropdown and click Registration."""
        self.open_auth_dropdown()
        self.page.get_by_role("link", name=re.compile(r"Registration", re.I)).first.click()

    def open_region_popover(self) -> None:
        """Open the Ship to / Language popover from the EN/BDT header badge."""
        self.region_currency_trigger.click()

    def click_expertise_card(self, card_title: str) -> None:
        """Click an 'Our Expertise' card by visible title."""
        self.page.get_by_text(card_title, exact=False).first.click()

    def click_top_category(self, category_name: str) -> None:
        """Click one of the Top Categories tiles (e.g. Bag, Shoes)."""
        self.page.get_by_text(category_name, exact=True).first.click()

    def select_product_hive_tab(self, tab_name: str) -> None:
        """Switch tabs in the 'Explore our MoveOn global product hive' section."""
        self.product_hive_heading.scroll_into_view_if_needed()
        self.page.get_by_text(tab_name, exact=True).first.click()
