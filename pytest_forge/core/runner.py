"""
ForgeRunner: Wraps pytest execution and returns structured results.

Builds pytest CLI arguments from ForgeConfig, captures output, and
returns a RunResult dataclass with pass/fail counts and timing.
"""
from __future__ import annotations

import io
import time
from dataclasses import dataclass, field
from typing import List, Optional

import pytest
from rich.console import Console
from rich.table import Table
from rich import box

from pytest_forge.core.config import ForgeConfig

console = Console()


@dataclass
class RunResult:
    """
    Structured result from a ForgeRunner test run.

    Attributes:
        total:       Total number of tests collected and run.
        passed:      Number of tests that passed.
        failed:      Number of tests that failed.
        skipped:     Number of tests that were skipped.
        duration:    Wall-clock duration of the run in seconds.
        flaky_tests: List of test node IDs identified as flaky.
        exit_code:   Raw pytest exit code (0 = all passed).
        stdout:      Captured standard output from pytest.
        stderr:      Captured standard error from pytest.
    """

    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    duration: float = 0.0
    flaky_tests: List[str] = field(default_factory=list)
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""

    @property
    def pass_rate(self) -> float:
        """Return the pass rate as a float between 0 and 1."""
        if self.total == 0:
            return 0.0
        return self.passed / self.total


class ForgeRunner:
    """
    Programmatic pytest runner for pytest-forge.

    Translates a ForgeConfig into pytest CLI arguments, executes pytest
    in-process, captures its output, and returns a RunResult.
    """

    def __init__(self, config: Optional[ForgeConfig] = None) -> None:
        """
        Initialise the runner.

        Args:
            config: Optional ForgeConfig.  If omitted, the active config is
                    loaded automatically via ForgeConfig.get_active_config().
        """
        self.config: ForgeConfig = config or ForgeConfig.get_active_config()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, test_path: str, config: Optional[ForgeConfig] = None) -> RunResult:
        """
        Execute pytest for the given *test_path* and return a RunResult.

        Args:
            test_path: Path to a file, directory, or node ID to pass to pytest.
            config:    Optional override config.  Falls back to ``self.config``.

        Returns:
            A populated RunResult dataclass.
        """
        cfg: ForgeConfig = config or self.config
        args: List[str] = self._build_args(test_path, cfg)

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()

        start: float = time.monotonic()
        plugin = _ResultCollector()

        exit_code: int = pytest.main(args, plugins=[plugin])

        duration: float = time.monotonic() - start

        result = RunResult(
            total=plugin.total,
            passed=plugin.passed,
            failed=plugin.failed,
            skipped=plugin.skipped,
            duration=round(duration, 3),
            flaky_tests=plugin.flaky_tests,
            exit_code=exit_code,
            stdout=stdout_buf.getvalue(),
            stderr=stderr_buf.getvalue(),
        )

        self._print_summary(result)
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_args(self, test_path: str, cfg: ForgeConfig) -> List[str]:
        """
        Build the list of CLI arguments for ``pytest.main``.

        Args:
            test_path: The pytest path or node ID to target.
            cfg:       Active ForgeConfig.

        Returns:
            A list of string arguments suitable for ``pytest.main``.
        """
        args: List[str] = [test_path, "-v", "--tb=short"]

        # Parallel execution
        if cfg.parallel_workers > 1:
            args += ["-n", str(cfg.parallel_workers)]

        # Retry on failure
        if cfg.retry_count > 0:
            args += ["--reruns", str(cfg.retry_count)]
            args += ["--reruns-delay", str(cfg.retry_delay)]

        # Allure results
        args += [f"--alluredir={cfg.allure_results_dir}"]

        # HTML report
        args += [f"--html={cfg.html_report_path}", "--self-contained-html"]

        return args

    def _print_summary(self, result: RunResult) -> None:
        """
        Print a rich-formatted summary table to the console.

        Args:
            result: The RunResult to summarise.
        """
        status_color = "green" if result.failed == 0 else "red"
        status_text = "PASSED" if result.failed == 0 else "FAILED"

        table = Table(
            title=f"[bold {status_color}]Test Run {status_text}[/bold {status_color}]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold magenta",
        )
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", justify="right")

        table.add_row("Total Tests", str(result.total))
        table.add_row("Passed", f"[green]{result.passed}[/green]")
        table.add_row("Failed", f"[red]{result.failed}[/red]")
        table.add_row("Skipped", f"[yellow]{result.skipped}[/yellow]")
        table.add_row("Duration", f"{result.duration:.2f}s")
        table.add_row("Pass Rate", f"{result.pass_rate:.1%}")
        if result.flaky_tests:
            table.add_row("Flaky Tests", f"[orange1]{len(result.flaky_tests)}[/orange1]")

        console.print(table)


# ---------------------------------------------------------------------------
# Internal plugin used by ForgeRunner to collect results
# ---------------------------------------------------------------------------

class _ResultCollector:
    """
    Lightweight pytest plugin that accumulates test outcomes in memory.

    Used internally by ForgeRunner; not part of the public API.
    """

    def __init__(self) -> None:
        self.passed: int = 0
        self.failed: int = 0
        self.skipped: int = 0
        self.flaky_tests: List[str] = []

    @property
    def total(self) -> int:
        """Total number of tests that were run (passed + failed + skipped)."""
        return self.passed + self.failed + self.skipped

    # pytest hooks -----------------------------------------------------------

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        """
        Accumulate per-test outcomes.

        Args:
            report: pytest's report object for the current test phase.
        """
        if report.when != "call":
            return
        if report.passed:
            self.passed += 1
        elif report.failed:
            self.failed += 1
            if hasattr(report, "wasxfail"):
                self.flaky_tests.append(report.nodeid)
        elif report.skipped:
            self.skipped += 1
