"""
Unit tests for ForgeRunner — pytest execution and result collection.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from pytest_forge.core.config import ForgeConfig
from pytest_forge.core.runner import ForgeRunner, RunResult


class TestRunResult:
    """Tests for the RunResult dataclass."""

    def test_pass_rate_all_passed(self) -> None:
        """pass_rate returns 1.0 when all tests pass."""
        result = RunResult(total=10, passed=10, failed=0, skipped=0)
        assert result.pass_rate == 1.0

    def test_pass_rate_all_failed(self) -> None:
        """pass_rate returns 0.0 when all tests fail."""
        result = RunResult(total=5, passed=0, failed=5, skipped=0)
        assert result.pass_rate == 0.0

    def test_pass_rate_mixed(self) -> None:
        """pass_rate calculates correctly with mixed results."""
        result = RunResult(total=10, passed=7, failed=2, skipped=1)
        assert result.pass_rate == pytest.approx(0.7)

    def test_pass_rate_no_tests(self) -> None:
        """pass_rate returns 0.0 when no tests were run."""
        result = RunResult(total=0)
        assert result.pass_rate == 0.0

    def test_run_result_fields(self) -> None:
        """RunResult has all expected fields with correct defaults."""
        result = RunResult()
        assert result.total == 0
        assert result.passed == 0
        assert result.failed == 0
        assert result.skipped == 0
        assert result.duration == 0.0
        assert result.flaky_tests == []
        assert result.exit_code == 0


class TestForgeRunner:
    """Tests for ForgeRunner.run() and argument building."""

    @pytest.fixture
    def config(self) -> ForgeConfig:
        """Minimal ForgeConfig for runner tests."""
        return ForgeConfig(
            environment="dev",
            parallel_workers=2,
            retry_count=1,
            retry_delay=0.5,
            allure_results_dir="./allure-results",
            html_report_path="./reports/report.html",
        )

    def test_run_returns_run_result(self, config: ForgeConfig) -> None:
        """test_run_returns_run_result: run() returns a RunResult instance."""
        runner = ForgeRunner(config)

        with patch("pytest_forge.core.runner.pytest") as mock_pytest:
            mock_pytest.main.return_value = 0
            result = runner.run("tests/", config)

        assert isinstance(result, RunResult)

    def test_failed_tests_counted(self, config: ForgeConfig) -> None:
        """test_failed_tests_counted: failed tests increment the failed counter."""
        runner = ForgeRunner(config)

        mock_report_pass = MagicMock()
        mock_report_pass.when = "call"
        mock_report_pass.passed = True
        mock_report_pass.failed = False
        mock_report_pass.skipped = False

        mock_report_fail = MagicMock()
        mock_report_fail.when = "call"
        mock_report_fail.passed = False
        mock_report_fail.failed = True
        mock_report_fail.skipped = False

        from pytest_forge.core.runner import _ResultCollector

        collector = _ResultCollector()
        collector.pytest_runtest_logreport(mock_report_pass)
        collector.pytest_runtest_logreport(mock_report_fail)

        assert collector.passed == 1
        assert collector.failed == 1
        assert collector.total == 2

    def test_parallel_workers_used(self, config: ForgeConfig) -> None:
        """test_parallel_workers_used: -n flag is included when workers > 1."""
        runner = ForgeRunner(config)
        args = runner._build_args("tests/", config)

        assert "-n" in args
        assert str(config.parallel_workers) in args

    def test_duration_recorded(self, config: ForgeConfig) -> None:
        """test_duration_recorded: run() records a positive duration."""
        runner = ForgeRunner(config)

        with patch("pytest_forge.core.runner.pytest") as mock_pytest:
            mock_pytest.main.return_value = 0
            result = runner.run("tests/", config)

        assert result.duration >= 0.0

    def test_allure_dir_in_args(self, config: ForgeConfig) -> None:
        """test_allure_dir_in_args: --alluredir argument is built from config."""
        runner = ForgeRunner(config)
        args = runner._build_args("tests/", config)

        allure_args = [a for a in args if "--alluredir" in a]
        assert len(allure_args) == 1
        assert config.allure_results_dir in allure_args[0]

    def test_html_report_in_args(self, config: ForgeConfig) -> None:
        """test_html_report_in_args: --html argument is built from config."""
        runner = ForgeRunner(config)
        args = runner._build_args("tests/", config)

        html_args = [a for a in args if "--html" in a]
        assert len(html_args) == 1

    def test_reruns_in_args(self, config: ForgeConfig) -> None:
        """test_reruns_in_args: --reruns flag is added when retry_count > 0."""
        runner = ForgeRunner(config)
        args = runner._build_args("tests/", config)

        assert "--reruns" in args
        assert str(config.retry_count) in args

    def test_no_parallel_when_single_worker(self) -> None:
        """test_no_parallel_when_single_worker: -n flag omitted when workers == 1."""
        cfg = ForgeConfig(parallel_workers=1)
        runner = ForgeRunner(cfg)
        args = runner._build_args("tests/", cfg)

        assert "-n" not in args
