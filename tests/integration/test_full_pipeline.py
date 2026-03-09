"""
Integration tests for the full pytest-forge pipeline.

Creates temporary test files, runs ForgeRunner on them, and asserts that
RunResult fields are correct and all output artefacts are generated.
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from pytest_forge.core.config import ForgeConfig
from pytest_forge.core.runner import ForgeRunner, RunResult
from pytest_forge.reporting.html_report import HtmlReportGenerator
from pytest_forge.reporting.metrics import MetricsCollector


@pytest.fixture
def simple_config(tmp_path: Path) -> ForgeConfig:
    """ForgeConfig wired to tmp_path for all output artefacts."""
    return ForgeConfig(
        environment="dev",
        parallel_workers=1,
        retry_count=0,
        allure_results_dir=str(tmp_path / "allure-results"),
        html_report_path=str(tmp_path / "reports" / "report.html"),
    )


@pytest.fixture
def passing_test_file(tmp_path: Path) -> Path:
    """Write a tiny pytest file that always passes."""
    test_file = tmp_path / "test_passing.py"
    test_file.write_text(
        "def test_always_pass():\n    assert True\n\ndef test_math():\n    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    return test_file


@pytest.fixture
def mixed_test_file(tmp_path: Path) -> Path:
    """Write a tiny pytest file with one passing and one failing test."""
    test_file = tmp_path / "test_mixed.py"
    test_file.write_text(
        "def test_pass():\n    assert True\n\ndef test_fail():\n    assert False\n",
        encoding="utf-8",
    )
    return test_file


@pytest.mark.integration
class TestFullPipeline:
    """End-to-end pipeline tests."""

    def test_runner_returns_run_result(
        self, simple_config: ForgeConfig, passing_test_file: Path
    ) -> None:
        """test_runner_returns_run_result: ForgeRunner.run() returns a RunResult."""
        runner = ForgeRunner(simple_config)

        with patch("pytest_forge.core.runner.pytest") as mock_pytest:
            mock_pytest.main.return_value = 0
            result = runner.run(str(passing_test_file), simple_config)

        assert isinstance(result, RunResult)
        assert result.exit_code == 0

    def test_html_report_generated(
        self, tmp_path: Path, simple_config: ForgeConfig
    ) -> None:
        """test_html_report_generated: HtmlReportGenerator creates the output file."""
        result = RunResult(total=5, passed=4, failed=1, skipped=0, duration=3.5)
        report_path = str(tmp_path / "reports" / "report.html")

        gen = HtmlReportGenerator()
        gen.generate(result, report_path)

        report_file = Path(report_path)
        assert report_file.exists()
        content = report_file.read_text(encoding="utf-8")
        assert "pytest-forge" in content
        assert "Passed" in content

    def test_html_report_contains_summary_cards(self, tmp_path: Path) -> None:
        """test_html_report_contains_summary_cards: report has all count cards."""
        result = RunResult(total=10, passed=8, failed=1, skipped=1, duration=5.0)
        report_path = str(tmp_path / "report.html")

        HtmlReportGenerator().generate(result, report_path)
        content = Path(report_path).read_text(encoding="utf-8")

        assert "Total" in content
        assert "Passed" in content
        assert "Failed" in content
        assert "Skipped" in content

    def test_metrics_json_updated(self, tmp_path: Path) -> None:
        """test_metrics_json_updated: MetricsCollector appends run to JSON file."""
        metrics_path = str(tmp_path / "forge_metrics.json")
        cfg = ForgeConfig(environment="dev", flakiness_threshold=0.2)
        mc = MetricsCollector(config=cfg, metrics_path=metrics_path)

        result = RunResult(total=5, passed=5, failed=0, skipped=0, duration=2.0)
        mc.record_run(result)

        import json

        data = json.loads(Path(metrics_path).read_text())
        assert len(data["runs"]) == 1
        assert data["runs"][0]["passed"] == 5

    def test_runner_build_args_single_worker(self, tmp_path: Path) -> None:
        """test_runner_build_args_single_worker: no -n flag when parallel_workers=1."""
        cfg = ForgeConfig(parallel_workers=1, retry_count=0, allure_results_dir=str(tmp_path))
        runner = ForgeRunner(cfg)
        args = runner._build_args("tests/", cfg)
        assert "-n" not in args

    def test_runner_build_args_multi_worker(self, tmp_path: Path) -> None:
        """test_runner_build_args_multi_worker: -n flag included for parallel workers."""
        cfg = ForgeConfig(parallel_workers=4, retry_count=0, allure_results_dir=str(tmp_path))
        runner = ForgeRunner(cfg)
        args = runner._build_args("tests/", cfg)
        assert "-n" in args
        assert "4" in args

    def test_run_result_pass_rate_all_pass(self) -> None:
        """test_run_result_pass_rate_all_pass: 100% pass rate when no failures."""
        result = RunResult(total=10, passed=10, failed=0, skipped=0)
        assert result.pass_rate == pytest.approx(1.0)

    def test_metrics_flaky_detection(self, tmp_path: Path) -> None:
        """test_metrics_flaky_detection: repeated flaky tests surface in get_flaky_tests."""
        metrics_path = str(tmp_path / "forge_metrics.json")
        cfg = ForgeConfig(flakiness_threshold=0.3)
        mc = MetricsCollector(config=cfg, metrics_path=metrics_path)

        flaky_id = "tests::test_flaky_candidate"
        for i in range(10):
            mc.record_run(RunResult(
                total=1, passed=0, failed=1,
                flaky_tests=[flaky_id] if i < 5 else [],
            ))

        flaky = mc.get_flaky_tests()
        assert any(f["test_id"] == flaky_id for f in flaky)
