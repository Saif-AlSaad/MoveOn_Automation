"""Page Object Model (POM) classes for MoveOn Global Bangladesh (BD_en)."""

from pages.base_page import BasePage
from pages.contact_page import ContactPage
from pages.cost_calculator_page import CostCalculatorPage
from pages.gated_services_page import GatedServicesPage
from pages.home_page import HomePage
from pages.login_page import LoginPage
from pages.product_page import ProductPage
from pages.registration_page import RegistrationPage

__all__ = [
    "BasePage",
    "HomePage",
    "LoginPage",
    "RegistrationPage",
    "ProductPage",
    "CostCalculatorPage",
    "GatedServicesPage",
    "ContactPage",
]
