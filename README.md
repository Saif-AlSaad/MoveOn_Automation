# MoveOn Website – Playwright + Pytest Test Automation Framework

Professional Page Object Model (POM) web test automation framework targeting **[MoveOn Global (Bangladesh - EN)](https://moveon.global/BD_en)**.

## Tech Stack

- **Language:** Python 3.11+
- **Browser Automation:** Playwright (Chromium default, with Firefox and WebKit support)
- **Test Runner:** Pytest
- **Design Pattern:** Page Object Model (POM)
- **Configuration:** `python-dotenv`
- **Reporting:** Allure Report, Pytest HTML (`pytest-html`), and JUnit XML

## Project Structure

```text
MoveOn-Automation-Testing/
├── config/
│   └── settings.py                 # Centralized .env-backed settings & verified MoveOn URLs
├── pages/
│   ├── base_page.py                # Shared Playwright actions, modal handling, and assertions
│   ├── home_page.py                # Homepage, header menus, search bar, product hive, footer
│   ├── login_page.py               # Sign In (/auth/login) and Password Recovery (/auth/recovery)
│   ├── registration_page.py        # Registration (/auth/registration)
│   ├── product_page.py             # Product listing, filters, sorting, and Product Detail Page
│   ├── cost_calculator_page.py     # Public Shipping Cost Calculator (/BD_en/cost-calculation)
│   ├── gated_services_page.py      # Auth-gated Ship for Me and RFQ access checks
│   └── contact_page.py             # Support (/BD_en/contact-us) and Talk to the Expert form
├── tests/
│   ├── test_home.py                # TC_HOME_001 – TC_HOME_006
│   ├── test_navigation.py          # TC_NAV_001 – TC_NAV_005
│   ├── test_login.py               # TC_LOGIN_001 – TC_LOGIN_006
│   ├── test_registration.py        # TC_REG_001 – TC_REG_004
│   ├── test_products.py            # TC_PROD_001 – TC_PROD_005
│   ├── test_cost_calculator.py     # TC_CALC_001 – TC_CALC_005
│   ├── test_gated_services.py      # TC_SHIP_001 – TC_SHIP_003, TC_RFQ_001
│   └── test_contact.py             # TC_CONT_001 – TC_CONT_004
├── test_data/
│   ├── auth_data.json
│   ├── calculator_data.json
│   ├── contact_data.json
│   └── search_data.json
├── utils/
│   ├── data_loader.py              # Cached JSON dataset loader
│   ├── logger.py                   # Session file + console logging
│   ├── screenshot_manager.py       # Failure screenshot capture + Allure attachment
│   └── test_helpers.py             # URL query parsing and Allure text helpers
├── docs/
│   ├── MODULE_INVENTORY.md         # Phase 1 live exploration & automation scope
│   ├── TEST_CASE_INVENTORY.md      # Full 39-test-case matrix
│   └── EXECUTION_SUMMARY.md        # Execution summary & environment notes
├── reports/                        # Generated HTML, JUnit XML, Allure results, Playwright traces
├── screenshots/                    # Failure PNG screenshots
├── logs/                           # Timestamped execution logs
├── conftest.py                     # Multi-browser fixtures, failure screenshot & trace hooks
├── pytest.ini                      # Default reporting flags and test markers
├── requirements.txt
└── .env.example
```

## Setup & Installation

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\Activate.ps1     # Windows PowerShell
# .venv\Scripts\activate.bat     # Windows CMD

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Install Playwright browser binaries
playwright install chromium firefox webkit

# 4. Create local environment file (never commit real credentials)
cp .env.example .env
```

## Execution Commands

### Run All Tests (Default: Chromium Headless + HTML + JUnit XML + Allure Results)
```bash
pytest
```

### Run Individual Modules
```bash
pytest tests/test_home.py
pytest tests/test_navigation.py
pytest tests/test_login.py
pytest tests/test_registration.py
pytest tests/test_products.py
pytest tests/test_cost_calculator.py
pytest tests/test_gated_services.py
pytest tests/test_contact.py
```

### Run Test Suites by Marker
```bash
pytest -m smoke
pytest -m functional
pytest -m negative
pytest -m regression
pytest -m ui
pytest -m cross_browser
```

### Headed vs. Headless Mode
```bash
# Headed mode (with optional slow-motion in ms)
pytest --headed --slow-mo=250

# Headless mode (default)
HEADLESS=true pytest
```

### Cross-Browser Execution
```bash
pytest --browser-name=chromium
pytest --browser-name=firefox
pytest --browser-name=webkit

# Cross-browser smoke matrix
pytest -m cross_browser --browser-name=firefox
pytest -m cross_browser --browser-name=webkit
```

### Parallel Execution
```bash
pytest -n auto
```

## Reporting Commands

All three report formats are pre-configured in `pytest.ini`:

1. **Pytest HTML Report:** `reports/pytest_report.html`
   ```bash
   pytest --html=reports/pytest_report.html --self-contained-html
   ```
2. **JUnit XML Report (CI/CD):** `reports/junit_results.xml`
   ```bash
   pytest --junitxml=reports/junit_results.xml
   ```
3. **Allure Report:**
   ```bash
   # Step 1: Execute tests and collect raw results
   pytest --alluredir=reports/allure-results

   # Step 2: Generate static HTML dashboard (requires Allure CLI)
   allure generate reports/allure-results -o reports/allure-report --clean

   # Step 3: Open interactive dashboard in browser
   allure open reports/allure-report
   ```

## QA Safety & Ethics Policy

- No real orders, payments, RFQs, shipping requests, or live customer inquiries are submitted.
- No live user accounts are created; registration and login tests validate client/server error handling using `.invalid` non-routable emails.
- No credentials are hardcoded in source code; optional approved test accounts are loaded exclusively via `.env`.

## Author

**Saif Al Saad**  
Software Engineering  
Major: Software Testing & Quality Assurance  
Daffodil International University
