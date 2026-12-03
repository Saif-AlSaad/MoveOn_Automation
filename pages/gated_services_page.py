"""Page Object for auth-gated services: Ship for Me and Request for Quotation (RFQ)."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from config.settings import settings
from pages.base_page import BasePage


class GatedServicesPage(BasePage):
    """Encapsulates public landing pages and login redirections for Ship for Me & RFQ."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.ship_for_me_landing_url = settings.ship_for_me_landing_url
        self.ship_for_me_form_url = settings.ship_for_me_form_url
        self.rfq_url = settings.rfq_url

        self.lets_ship_now_btn: Locator = (
            page.get_by_role("button", name=re.compile(r"Let['’]s Ship Now", re.I))
            .or_(page.get_by_role("link", name=re.compile(r"Let['’]s Ship Now", re.I)))
            .first
        )

    def open_ship_for_me_landing(self, dismiss_modal: bool = True) -> GatedServicesPage:
        self.navigate(self.ship_for_me_landing_url)
        if dismiss_modal:
            self.dismiss_user_type_modal_if_present()
        return self

    def click_lets_ship_now(self) -> None:
        self.lets_ship_now_btn.click()

    def open_ship_for_me_form_direct(self) -> GatedServicesPage:
        self.navigate(self.ship_for_me_form_url)
        return self

    def open_rfq_direct(self) -> GatedServicesPage:
        self.navigate(self.rfq_url)
        return self
