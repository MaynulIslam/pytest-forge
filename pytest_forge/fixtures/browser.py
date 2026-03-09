"""
Browser fixtures for pytest-forge.

Provides session-scoped Playwright browser context and function-scoped
page fixtures.  Configuration is read from ForgeConfig; screenshots are
captured automatically on failure via ScreenshotPlugin.
"""
from __future__ import annotations

from typing import Generator

import pytest

from pytest_forge.core.config import ForgeConfig


# ---------------------------------------------------------------------------
# Session-scoped browser context
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def forge_config() -> ForgeConfig:
    """
    Session-scoped ForgeConfig fixture.

    Returns:
        The active ForgeConfig for the current environment.
    """
    return ForgeConfig.get_active_config()


@pytest.fixture(scope="session")
def browser_context(forge_config: ForgeConfig):  # type: ignore[no-untyped-def]
    """
    Launch a Playwright browser context for the whole test session.

    The browser type (chromium / firefox / webkit) and headless mode are
    read from ForgeConfig.  The context — and the underlying browser
    process — are closed once the session ends.

    Args:
        forge_config: Active ForgeConfig injected by pytest.

    Yields:
        A Playwright ``BrowserContext`` object.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser_type = getattr(pw, forge_config.browser, pw.chromium)
        browser = browser_type.launch(headless=forge_config.headless)
        context = browser.new_context()
        context.set_default_timeout(forge_config.timeout)
        yield context
        context.close()
        browser.close()


# ---------------------------------------------------------------------------
# Function-scoped page
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def page(
    browser_context,  # type: ignore[no-untyped-def]
    forge_config: ForgeConfig,
    request: pytest.FixtureRequest,
) -> Generator:
    """
    Open a new browser page for each test function.

    On test failure, captures a screenshot via ScreenshotPlugin if
    ``screenshot_on_failure`` is enabled in ForgeConfig.

    Args:
        browser_context: Session-scoped Playwright BrowserContext.
        forge_config:    Active ForgeConfig.
        request:         pytest FixtureRequest used to inspect test outcome.

    Yields:
        A Playwright ``Page`` object ready for interaction.
    """
    pg = browser_context.new_page()
    pg.set_default_timeout(forge_config.timeout)

    yield pg

    # Screenshot on failure
    if forge_config.screenshot_on_failure and request.node.rep_call.failed:  # type: ignore[union-attr]
        try:
            from pytest_forge.plugins.screenshot import ScreenshotPlugin

            sp = ScreenshotPlugin(forge_config)
            test_name = request.node.nodeid.replace("/", "_").replace("::", "__")
            sp.capture(pg, test_name)
        except Exception:
            pass

    pg.close()


# ---------------------------------------------------------------------------
# Hook to attach outcome to request node so `page` fixture can inspect it
# ---------------------------------------------------------------------------

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):  # type: ignore[no-untyped-def]
    """
    Expose the test call outcome on ``item`` so browser fixtures can check it.

    Args:
        item: The test item being reported.
        call: The CallInfo for the current phase.
    """
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)
