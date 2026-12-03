# MoveOn Automation Framework – Execution Summary

## 1. Environment & Verification Status

| Metric | Value |
| :--- | :--- |
| **Target Application** | `https://moveon.global/BD_en` |
| **Total Implemented Test Cases** | **39** (across 8 modules) |
| **Static Verification (Build Sandbox)** | **PASS** – All Python modules compiled (`py_compile`), all JSON datasets parsed, and all 39 `TC_*` IDs verified 1-to-1 against `docs/TEST_CASE_INVENTORY.md` |
| **Live Browser Execution (Build Sandbox)** | **Not Executed** – Outbound internet access and package installation (`pip install`) are disabled in the sandbox environment, and `playwright`, `pytest`, `pytest-html`, and `allure-pytest` are not pre-installed here. Per QA integrity standards, no execution metrics, HTML/Allure/JUnit reports, or screenshots were fabricated. |

## 2. Module-Wise Test Case Breakdown

| Module | Test File | Implemented Cases | Executed | Passed | Failed | Skipped |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Homepage | `tests/test_home.py` | 6 | 0 | 0 | 0 | 0 |
| Navigation & Footer | `tests/test_navigation.py` | 5 | 0 | 0 | 0 | 0 |
| Sign In & Password Recovery | `tests/test_login.py` | 6 | 0 | 0 | 0 | 0 |
| Registration | `tests/test_registration.py` | 4 | 0 | 0 | 0 | 0 |
| Product Browsing & Search | `tests/test_products.py` | 5 | 0 | 0 | 0 | 0 |
| Shipping Cost Calculator | `tests/test_cost_calculator.py` | 5 | 0 | 0 | 0 | 0 |
| Auth-Gated Services (Ship for Me & RFQ) | `tests/test_gated_services.py` | 4 | 0 | 0 | 0 | 0 |
| Contact & Support | `tests/test_contact.py` | 4 | 0 | 0 | 0 | 0 |
| **Total** | **8 Suites** | **39** | **0** | **0** | **0** | **0** |

## 3. Automation Limitations & Notes

1. **Authenticated Workflows:** User Dashboard, My Orders, My Shipment, Ship-for-Me form submission (`/BD_en/ship-for-me`), and RFQ form submission (`/BD_en/request-for-quotation`) require authenticated MoveOn accounts and are gated behind Ory Kratos login.
2. **Transaction Safety:** Real checkout, payments, live registration creation, and live Talk-to-Expert ticket submissions are intentionally excluded to avoid polluting production data.
3. **First-Run Local Execution:** Run the following commands on your machine to execute all 39 tests and populate `reports/pytest_report.html`, `reports/junit_results.xml`, `reports/allure-results/`, `screenshots/`, and `logs/`:

```bash
pip install -r requirements.txt
playwright install chromium firefox webkit
pytest
allure generate reports/allure-results -o reports/allure-report --clean
```
