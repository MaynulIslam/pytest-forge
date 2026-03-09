"""
ForgePlugin: Core pytest plugin hooks for pytest-forge.

Registered automatically via the ``pytest11`` entry point defined in
pyproject.toml.  Handles configuration loading, per-test result tracking,
screenshot capture on failure, and post-session reporting.
"""
from __future__ import annotations

from typing import Dict, Generator, List, Optional
import pytest

from pytest_forge.core.config import ForgeConfig


# ---------------------------------------------------------------------------
# Session-level state (shared between hooks)
# ---------------------------------------------------------------------------

_session_config: Optional[ForgeConfig] = None
_test_results: List[Dict] = []


# ---------------------------------------------------------------------------
# Plugin class
# ---------------------------------------------------------------------------

class ForgePlugin:
    """
    Core pytest plugin for pytest-forge.

    Registered automatically via the ``pytest11`` entry point.  Hooks into
    the pytest lifecycle to load configuration, capture per-test results,
    take screenshots on failure, and trigger post-session reporting.
    """

    def __init__(self) -> None:
        """Initialise the plugin with empty state."""
        self.config: Optional[ForgeConfig] = None
        self.results: List[Dict] = []

    # ------------------------------------------------------------------
    # pytest hooks
    # ------------------------------------------------------------------

    def pytest_configure(self, config: pytest.Config) -> None:
        """
        Load ForgeConfig early in the session and register custom markers.

        Args:
            config: The pytest Config object for the current session.
        """
        global _session_config

        try:
            self.config = ForgeConfig.get_active_config()
        except Exception:
            self.config = ForgeConfig()

        _session_config = self.config

        # Register custom markers so pytest doesn't warn about unknown ones
        config.addinivalue_line("markers", "slow: marks tests as slow (may be skipped in fast CI)")
        config.addinivalue_line("markers", "integration: marks tests requiring external services")
        config.addinivalue_line("markers", "flaky: marks tests as known-flaky (retried automatically)")

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """
        Capture per-test pass/fail/skip and store in memory.

        Args:
            report: pytest TestReport for the current test phase.
        """
        if report.when != "call":
            return

        result_entry: Dict = {
            "nodeid": report.nodeid,
            "outcome": report.outcome,
            "duration": getattr(report, "duration", 0.0),
            "longrepr": str(report.longrepr) if report.longrepr else None,
        }
        self.results.append(result_entry)
        _test_results.append(result_entry)

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(
        self, item: pytest.Item, call: pytest.CallInfo
    ) -> Generator[None, None, None]:
        """
        Capture screenshot on failure if a Playwright ``page`` fixture is active.

        Args:
            item: The currently-executing test item.
            call: The CallInfo object for the current test phase.
        """
        outcome = yield
        report: pytest.TestReport = outcome.get_result()

        if (
            report.when == "call"
            and report.failed
            and self.config
            and self.config.screenshot_on_failure
        ):
            page = item.funcargs.get("page") if hasattr(item, "funcargs") else None
            if page is not None:
                try:
                    from pytest_forge.plugins.screenshot import ScreenshotPlugin
                    sp = ScreenshotPlugin(self.config)
                    sp.capture_on_failure(page, report)
                except Exception:
                    pass  # Never let screenshot capture crash the test run

    def pytest_sessionfinish(
        self, session: pytest.Session, exitstatus: int
    ) -> None:
        """
        Trigger HTML report generation, Slack notifications, and metrics save.

        Args:
            session:    The pytest Session that just finished.
            exitstatus: The numeric exit status (0 = all passed).
        """
        if not self.results:
            return

        # Build a lightweight RunResult for reporting
        from pytest_forge.core.runner import RunResult

        passed = sum(1 for r in self.results if r["outcome"] == "passed")
        failed = sum(1 for r in self.results if r["outcome"] == "failed")
        skipped = sum(1 for r in self.results if r["outcome"] == "skipped")
        duration = sum(r.get("duration", 0.0) for r in self.results)

        run_result = RunResult(
            total=len(self.results),
            passed=passed,
            failed=failed,
            skipped=skipped,
            duration=round(duration, 3),
        )

        cfg = self.config or ForgeConfig()

        # HTML report
        try:
            from pytest_forge.reporting.html_report import HtmlReportGenerator
            gen = HtmlReportGenerator()
            gen.generate(run_result, cfg.html_report_path)
        except Exception:
            pass

        # Slack notification
        try:
            if cfg.slack_webhook_url and (
                "failure" in cfg.slack_notify_on and failed > 0
                or "always" in cfg.slack_notify_on
            ):
                from pytest_forge.plugins.slack_notify import SlackNotifier
                notifier = SlackNotifier(cfg)
                import asyncio
                asyncio.get_event_loop().run_until_complete(
                    notifier.notify_session_summary(run_result)
                )
        except Exception:
            pass

        # Metrics
        try:
            from pytest_forge.reporting.metrics import MetricsCollector
            mc = MetricsCollector()
            mc.record_run(run_result)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Entry-point function expected by pytest11 plugin discovery
# ---------------------------------------------------------------------------

def pytest_configure(config: pytest.Config) -> None:  # pragma: no cover
    """Register ForgePlugin with the pytest plugin manager."""
    config.pluginmanager.register(ForgePlugin(), "forge_plugin")
