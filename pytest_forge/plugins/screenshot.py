"""
ScreenshotPlugin: Automatic screenshot capture on test failure.

Saves PNG screenshots to a date-partitioned directory, attaches them to
the Allure report, and gracefully handles the case where no Playwright
``page`` object is available.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pytest

from pytest_forge.core.config import ForgeConfig


class ScreenshotPlugin:
    """
    Captures Playwright screenshots and integrates with Allure reporting.

    Attributes:
        config:          Active ForgeConfig instance.
        screenshots_dir: Root directory where screenshots are saved.
    """

    def __init__(
        self,
        config: Optional[ForgeConfig] = None,
        screenshots_dir: str = "./screenshots",
    ) -> None:
        """
        Initialise the ScreenshotPlugin.

        Args:
            config:          ForgeConfig.  Loaded automatically if omitted.
            screenshots_dir: Root directory for screenshot storage.
        """
        self.config: ForgeConfig = config or ForgeConfig.get_active_config()
        self.screenshots_dir: Path = Path(screenshots_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def capture(self, page: Any, test_name: str) -> str:
        """
        Capture a full-page screenshot and save it to disk.

        The screenshot is stored under::

            {screenshots_dir}/{YYYY-MM-DD}/{test_name}_{HH-MM-SS-ffffff}.png

        Args:
            page:      A Playwright ``Page`` object.
            test_name: Human-readable name used to build the filename.

        Returns:
            The absolute path to the saved screenshot file.

        Raises:
            RuntimeError: If Playwright raises during the screenshot call.
        """
        today: str = datetime.now().strftime("%Y-%m-%d")
        timestamp: str = datetime.now().strftime("%H-%M-%S-%f")
        safe_name: str = "".join(c if c.isalnum() or c in "-_" else "_" for c in test_name)
        filename: str = f"{safe_name}_{timestamp}.png"

        output_dir: Path = self.screenshots_dir / today
        output_dir.mkdir(parents=True, exist_ok=True)

        screenshot_path: Path = output_dir / filename
        page.screenshot(path=str(screenshot_path), full_page=True)
        return str(screenshot_path.resolve())

    def capture_on_failure(self, page: Optional[Any], report: pytest.TestReport) -> None:
        """
        Capture a screenshot and attach it to the Allure report on test failure.

        No-op if *page* is ``None`` or if screenshot capture raises an error.

        Args:
            page:   A Playwright ``Page`` object, or ``None``.
            report: The pytest TestReport for the failing test.
        """
        if page is None:
            return

        # Derive a clean test name from the node ID
        test_name: str = report.nodeid.replace("/", "_").replace("::", "__")

        try:
            screenshot_path: str = self.capture(page, test_name)
            self._attach_to_allure(screenshot_path, test_name)
        except Exception:
            pass  # Never let screenshot capture propagate and mask the real failure

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _attach_to_allure(self, path: str, name: str) -> None:
        """
        Attach a screenshot file to the current Allure report step.

        Args:
            path: Filesystem path to the PNG file.
            name: Display name shown in the Allure UI.
        """
        try:
            import allure

            with open(path, "rb") as fh:
                allure.attach(
                    fh.read(),
                    name=name,
                    attachment_type=allure.attachment_type.PNG,
                )
        except Exception:
            pass  # Allure may not be installed; fail silently
