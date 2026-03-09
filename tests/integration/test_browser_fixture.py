"""
Integration tests for the browser fixture module.

These tests verify that the fixture infrastructure is importable and
correctly structured.  Full browser tests require a display and are
marked with @pytest.mark.integration so they can be excluded in
headless-only CI environments.
"""
from __future__ import annotations

import pytest

from pytest_forge.core.config import ForgeConfig


@pytest.mark.integration
class TestBrowserFixtureModule:
    """Tests for browser fixture configuration and behaviour."""

    def test_browser_module_importable(self) -> None:
        """test_browser_module_importable: browser fixture module loads without error."""
        from pytest_forge.fixtures import browser  # noqa: F401

        assert hasattr(browser, "page")
        assert hasattr(browser, "browser_context")

    def test_config_defaults_for_browser(self) -> None:
        """test_config_defaults_for_browser: default config has correct browser settings."""
        cfg = ForgeConfig()
        assert cfg.browser in ("chromium", "firefox", "webkit")
        assert isinstance(cfg.headless, bool)
        assert cfg.timeout > 0

    def test_screenshot_on_failure_default(self) -> None:
        """test_screenshot_on_failure_default: screenshot_on_failure is True by default."""
        cfg = ForgeConfig()
        assert cfg.screenshot_on_failure is True

    def test_custom_browser_config(self) -> None:
        """test_custom_browser_config: custom browser type is stored correctly."""
        cfg = ForgeConfig(browser="firefox", headless=False)
        assert cfg.browser == "firefox"
        assert cfg.headless is False
