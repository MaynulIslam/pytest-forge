# Contributing to pytest-forge

Thank you for your interest in contributing! This guide will help you get set up, understand the codebase, and submit high-quality changes.

---

## Table of Contents

- [Development Setup](#development-setup)
- [Running Tests](#running-tests)
- [Code Style Guidelines](#code-style-guidelines)
- [How to Write Plugins](#how-to-write-plugins)
- [Pull Request Process](#pull-request-process)

---

## Development Setup

### Prerequisites

- Python 3.11+
- [Playwright](https://playwright.dev/python/) system dependencies (installed automatically by `make install`)
- Git

### Steps

```bash
# 1. Fork and clone the repository
git clone https://github.com/<your-username>/pytest-forge.git
cd pytest-forge

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install the package and all dev dependencies
make install
# Equivalent to: pip install -e ".[dev]" && playwright install chromium

# 4. Install pre-commit hooks (optional but recommended)
pre-commit install
```

---

## Running Tests

| Command | What it does |
|---|---|
| `make test` | Unit tests only (fast, no external deps) |
| `make test-integration` | Integration tests (may need postgres running) |
| `make test-all` | Full suite + Allure results |
| `make test-parallel` | Full suite in parallel (`-n auto`) |
| `make report` | Open Allure report in browser |

To run a single test file:

```bash
pytest tests/unit/test_config.py -v
```

To run with a specific environment config:

```bash
FORGE_ENV=staging pytest tests/ -v
```

---

## Code Style Guidelines

We follow strict but pragmatic style rules enforced via CI:

### Formatting

- **black** with `line-length = 88` — run `make format` to auto-fix
- No trailing whitespace; files must end with a newline

### Linting

- **flake8** — max line length 88, `E203` and `W503` ignored
- **mypy** in strict mode — all public functions must have full type hints

### Docstrings

- Every public class and method must have a Google-style docstring
- Describe *what* the method does, its *Args*, and its *Returns*/*Raises*

### Imports

- Standard library first, then third-party, then local — separated by blank lines
- Use `from __future__ import annotations` at the top of every source file

### Type hints

- All function signatures must be fully annotated
- Use `Optional[X]` instead of `X | None` (supports Python 3.9 back-compat)

---

## How to Write Plugins

pytest-forge is extensible via standard pytest plugin hooks.

### 1. Create your plugin class

```python
# my_custom_plugin.py
from __future__ import annotations
import pytest

class MyPlugin:
    """My custom pytest-forge plugin."""

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """React to each test result."""
        if report.when == "call" and report.failed:
            print(f"[MyPlugin] FAILED: {report.nodeid}")

    def pytest_sessionfinish(self, session: pytest.Session, exitstatus: int) -> None:
        """Do something after all tests complete."""
        print(f"[MyPlugin] Session finished with exit code {exitstatus}")
```

### 2. Register it in conftest.py

```python
# tests/conftest.py
from my_custom_plugin import MyPlugin

def pytest_configure(config: pytest.Config) -> None:
    config.pluginmanager.register(MyPlugin(), "my_plugin")
```

### 3. Package it as a pytest11 entry point (for reusable plugins)

In your `pyproject.toml`:

```toml
[project.entry-points."pytest11"]
my-plugin = "my_package.my_custom_plugin"
```

### Available hooks

pytest-forge does not restrict which pytest hooks you can implement.
See the [pytest hook reference](https://docs.pytest.org/en/stable/reference/reference.html#hooks) for the full list.

---

## Pull Request Process

1. **Create a feature branch** from `develop`:

   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feat/my-feature
   ```

2. **Write tests** — every non-trivial change needs unit or integration test coverage.

3. **Ensure all checks pass**:

   ```bash
   make lint        # black + flake8 + mypy
   make test-all    # full test suite
   ```

4. **Commit** using [Conventional Commits](https://www.conventionalcommits.org/):

   ```
   feat: add XML report adapter
   fix: handle None page in ScreenshotPlugin
   docs: update configuration table in README
   test: add edge-case coverage for SmartRetry
   ```

5. **Open a Pull Request** against `develop` with:
   - A clear title and description
   - Reference to any related issues (`Closes #42`)
   - Screenshots / Allure report excerpts for UI changes

6. A maintainer will review within 2 business days.  Please address all review comments before merging.

---

Thank you for making pytest-forge better!
