# Changelog

All notable changes to pytest-forge will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

---

## [1.0.0] - 2024-01-15

### Added

- **Core framework**
  - `ForgeConfig`: Pydantic-Settings powered configuration class with YAML loading and multi-environment support (`dev`, `staging`, `prod`)
  - `ForgeRunner`: Programmatic pytest wrapper returning structured `RunResult` dataclass with pass/fail counts, duration, and flaky-test list
  - `ForgePlugin`: pytest plugin hooks for configuration loading, per-test result tracking, screenshot capture on failure, and post-session reporting

- **Plugin system**
  - `SmartRetry`: Exponential-backoff retry engine with per-test failure history persisted to `.forge_retry_cache.json`
  - `ScreenshotPlugin`: Automatic Playwright screenshot capture on test failure, saved to date-partitioned directories with Allure attachment
  - `SlackNotifier`: Async Block Kit webhook notifications for individual failures and session summaries

- **Reporting**
  - `AllureAdapter`: Convenience wrapper for allure-python-commons (attach screenshots/logs, set labels, description, severity)
  - `HtmlReportGenerator`: Self-contained single-file HTML report with summary cards, colour-coded results table, Chart.js donut and bar charts, and flaky-tests section
  - `MetricsCollector`: JSON-backed run history store with flakiness scoring, trend analysis, and overall health score

- **Fixtures**
  - `browser_context` (session-scoped) and `page` (function-scoped) Playwright fixtures reading browser type and headless mode from `ForgeConfig`
  - `ApiClient`: async `httpx`-backed HTTP client with base URL injection, auth token support, and rich request/response logging; `api_client` pytest fixture
  - `DatabaseFixture` / `db_session` / `db_engine`: SQLAlchemy session with automatic rollback, `execute_query`, `insert`, and `truncate` helpers; graceful skip when `db_url` is not configured

- **Utilities**
  - `DataFactory`: Faker-powered test data generator for users, products, orders, and credit cards; seeded for reproducibility
  - `WaitUtils`: Polling helpers for generic conditions, Playwright element visibility, HTTP endpoint readiness, and database record existence
  - `ForgeAssert`: Descriptive HTTP assertion helpers (`status_code`, `json_contains`, `response_time`, `schema`) plus soft-assert context manager

- **Configuration files**
  - `configs/dev.yml`, `configs/staging.yml`, `configs/prod.yml` — ready-to-use environment configurations

- **Build & CI/CD**
  - `pyproject.toml` with full PEP 517/518 metadata and `pytest11` entry point
  - `Makefile` with `install`, `test`, `test-integration`, `test-all`, `test-parallel`, `report`, `lint`, `clean`, `docker-up`, `docker-down` targets
  - GitHub Actions CI workflow: lint → unit tests → integration tests → docker build
  - GitHub Actions release workflow: build → PyPI publish → GitHub Release with CHANGELOG notes

- **Docker**
  - `docker/Dockerfile`: Python 3.11-slim image with Playwright Chromium and all system dependencies
  - `docker/docker-compose.yml`: `test-runner` + `postgres:15-alpine` + `allure` services

- **Documentation**
  - `README.md` with badges, quick start, full configuration reference, code examples, architecture diagram
  - `CONTRIBUTING.md` with development setup and plugin authoring guide
  - `CHANGELOG.md` (this file)

- **Examples**
  - `examples/sample_web_test.py`: realistic Playwright test using `page`, `WaitUtils`, and `DataFactory`
  - `examples/sample_api_test.py`: realistic API test using `api_client`, `ForgeAssert`, and `DataFactory`

---

[Unreleased]: https://github.com/mdmaynulislam/pytest-forge/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/mdmaynulislam/pytest-forge/releases/tag/v1.0.0
