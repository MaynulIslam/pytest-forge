# pytest-forge

[![CI](https://github.com/mdmaynulislam/pytest-forge/actions/workflows/ci.yml/badge.svg)](https://github.com/mdmaynulislam/pytest-forge/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PyPI version](https://img.shields.io/pypi/v/pytest-forge.svg)](https://pypi.org/project/pytest-forge/)

> A production-grade, plugin-based Python test automation framework built for scale — parallel execution, multi-environment config, flakiness detection, and rich reporting out of the box.

---

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Writing Tests](#writing-tests)
- [Plugin System](#plugin-system)
- [Parallel Execution](#parallel-execution)
- [Flakiness Detection](#flakiness-detection)
- [Reporting](#reporting)
- [Docker Usage](#docker-usage)
- [CI/CD Integration](#cicd-integration)
- [Architecture](#architecture)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **Parallel Execution** — Run tests across multiple workers with `pytest-xdist`; configurable worker count per environment
- **Multi-Environment Config** — Swap between `dev`, `staging`, and `prod` by setting a single env variable (`FORGE_ENV`)
- **Smart Retry & Flakiness Detection** — Exponential-backoff retries per test, JSON-persisted failure history, and automatic flakiness scoring
- **Rich Reporting** — Allure XML results + a self-contained HTML report with Chart.js visualisations generated automatically after each run
- **Playwright Browser Fixtures** — Session-scoped browser context and function-scoped page, screenshot-on-failure built in
- **API & Database Fixtures** — `httpx`-backed async API client and SQLAlchemy session fixture with automatic rollback
- **Slack Notifications** — Block Kit webhook messages for failures or full session summaries, sent via `httpx` async

---

## Quick Start

```bash
# 1. Install pytest-forge
pip install pytest-forge

# 2. Install Playwright browsers
playwright install chromium

# 3. Create configs/dev.yml (or copy the sample)
cp configs/dev.yml.sample configs/dev.yml

# 4. Write a test
cat > tests/test_example.py << 'EOF'
from pytest_forge.utils.assertion import ForgeAssert

def test_basic(api_client):
    import asyncio
    resp = asyncio.get_event_loop().run_until_complete(api_client.get("/health"))
    ForgeAssert.status_code(resp, 200)
EOF

# 5. Run
FORGE_ENV=dev pytest tests/ -v
```

---

## Configuration

pytest-forge reads its configuration from YAML files in the `configs/` directory.
Set `FORGE_ENV` to the target environment (default: `dev`).

| Key | Default | Description |
|---|---|---|
| `base_url` | `http://localhost:8000` | Base URL under test |
| `environment` | `dev` | Active environment name |
| `parallel_workers` | `4` | pytest-xdist worker count |
| `retry_count` | `2` | Max retries per failing test |
| `retry_delay` | `1.0` | Initial backoff delay (seconds) |
| `screenshot_on_failure` | `true` | Capture screenshot on test failure |
| `headless` | `true` | Run browser headless |
| `browser` | `chromium` | Browser engine |
| `timeout` | `30000` | Default Playwright timeout (ms) |
| `flakiness_threshold` | `0.2` | Flakiness score cutoff |
| `allure_results_dir` | `./allure-results` | Allure output directory |
| `html_report_path` | `./reports/report.html` | HTML report output path |
| `slack_webhook_url` | `null` | Slack incoming webhook URL |
| `db_url` | `null` | SQLAlchemy database URL |

**Example `configs/staging.yml`:**

```yaml
base_url: "https://staging.example.com"
environment: "staging"
parallel_workers: 4
retry_count: 3
retry_delay: 2.0
flakiness_threshold: 0.15
```

---

## Writing Tests

### Web Test (Playwright)

```python
from playwright.sync_api import Page
from pytest_forge.utils.wait import WaitUtils
from pytest_forge.utils.data_factory import DataFactory

def test_login_page_loads(page: Page) -> None:
    """Verify the login page renders correctly."""
    page.goto("/login")
    WaitUtils.until_element_visible(page, "input[name='email']")
    assert page.title() == "Login — My App"

def test_form_submission(page: Page) -> None:
    """Submit the registration form with generated data."""
    factory = DataFactory(seed=42)
    user = factory.user()

    page.goto("/register")
    page.fill("input[name='name']", user["name"])
    page.fill("input[name='email']", user["email"])
    page.fill("input[name='password']", user["password"])
    page.click("button[type='submit']")

    WaitUtils.until_element_visible(page, ".success-message")
```

### API Test

```python
import asyncio
import pytest
from pytest_forge.fixtures.api_client import ApiClient
from pytest_forge.utils.assertion import ForgeAssert
from pytest_forge.utils.data_factory import DataFactory

@pytest.mark.asyncio
async def test_create_user(api_client: ApiClient) -> None:
    """POST /users creates a new user and returns 201."""
    user = DataFactory(seed=1).user()
    response = await api_client.post("/users", json=user)

    ForgeAssert.status_code(response, 201)
    ForgeAssert.json_contains(response, {"email": user["email"]})
    ForgeAssert.response_time(response, max_ms=500)

@pytest.mark.asyncio
async def test_response_schema(api_client: ApiClient) -> None:
    """GET /users returns a list matching the expected JSON schema."""
    schema = {
        "type": "array",
        "items": {
            "type": "object",
            "required": ["id", "name", "email"],
        },
    }
    response = await api_client.get("/users")
    ForgeAssert.schema(response.json(), schema)
```

### Soft Assertions

```python
from pytest_forge.utils.assertion import ForgeAssert

def test_user_profile(api_client):
    import asyncio
    resp = asyncio.get_event_loop().run_until_complete(api_client.get("/me"))

    with ForgeAssert.all_soft_assertions():
        ForgeAssert.soft_assert(resp.status_code == 200, "Status should be 200")
        ForgeAssert.soft_assert("email" in resp.json(), "Response must contain email")
        ForgeAssert.soft_assert("name" in resp.json(), "Response must contain name")
    # All soft failures are reported together
```

---

## Plugin System

Create a custom plugin by implementing pytest hooks and registering it via `conftest.py`:

```python
# my_plugin.py
class MyPlugin:
    def pytest_runtest_logreport(self, report):
        if report.failed:
            print(f"CUSTOM ALERT: {report.nodeid} failed!")

# conftest.py
from my_plugin import MyPlugin

def pytest_configure(config):
    config.pluginmanager.register(MyPlugin(), "my_plugin")
```

---

## Parallel Execution

```bash
# Use config value
FORGE_ENV=staging pytest tests/ -v

# Override worker count at CLI
pytest tests/ -n 8 -v

# Auto-detect available CPUs
pytest tests/ -n auto -v
```

---

## Flakiness Detection

pytest-forge maintains `.forge_retry_cache.json` — a per-test run history.
After each session, `MetricsCollector` computes flakiness scores:

```
flakiness_score = failures / total_runs  (last 50 runs)
```

Tests with `score > flakiness_threshold` are surfaced in:
- The HTML report (Flaky Tests section)
- The Allure report (tagged label)
- `MetricsCollector.get_flaky_tests()` API

Example output:

```
⚠️  Flaky Tests (2)
  tests/e2e/test_checkout.py::test_payment_modal  [score: 0.34]
  tests/api/test_auth.py::test_token_refresh      [score: 0.22]
```

---

## Reporting

### Allure Report

```bash
pytest tests/ --alluredir=./allure-results
allure serve ./allure-results
```

### HTML Report

Generated automatically after each run at `html_report_path` (default: `./reports/report.html`).
Open in any browser — no server required.

---

## Docker Usage

```bash
# Start all services (test runner + postgres + allure)
make docker-up

# View logs
docker-compose -f docker/docker-compose.yml logs -f test-runner

# Stop
make docker-down
```

---

## CI/CD Integration

pytest-forge ships with a GitHub Actions workflow (`.github/workflows/ci.yml`) that:

1. Runs `black`, `flake8`, and `mypy` on every push
2. Executes unit tests and uploads Allure results as artifacts
3. Runs integration tests against a live PostgreSQL service container
4. Builds the Docker image to verify it compiles cleanly

---

## Architecture

```
pytest-forge/
├── pytest_forge/
│   ├── core/          # Config, Runner, Hooks (pytest plugin entry point)
│   ├── plugins/       # Retry, Screenshot, Slack notifications
│   ├── reporting/     # Allure adapter, HTML generator, Metrics store
│   ├── fixtures/      # Browser (Playwright), API (httpx), Database (SQLAlchemy)
│   └── utils/         # DataFactory, WaitUtils, ForgeAssert
├── tests/
│   ├── unit/          # Fast, isolated tests (no external dependencies)
│   └── integration/   # Tests that exercise multiple components together
├── configs/           # dev.yml / staging.yml / prod.yml
├── .github/workflows/ # CI (lint + test + docker) and Release pipelines
└── docker/            # Dockerfile + docker-compose.yml
```

**Data flow:**

```
pytest session
    └─► ForgePlugin (hooks.py)
            ├─► ForgeConfig  (loaded from YAML / env vars)
            ├─► SmartRetry   (exponential backoff, flakiness cache)
            ├─► ScreenshotPlugin  (on failure)
            └─► sessionfinish
                    ├─► HtmlReportGenerator
                    ├─► MetricsCollector
                    └─► SlackNotifier
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, coding style guidelines, and the pull-request process.

---

## License

MIT — see [LICENSE](LICENSE) for details.
