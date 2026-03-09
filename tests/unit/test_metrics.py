"""
Unit tests for MetricsCollector — metrics persistence and analysis.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pytest_forge.core.config import ForgeConfig
from pytest_forge.core.runner import RunResult
from pytest_forge.reporting.metrics import MetricsCollector


@pytest.fixture
def metrics(tmp_path: Path) -> MetricsCollector:
    """MetricsCollector backed by a temporary metrics JSON file."""
    config = ForgeConfig(environment="dev", flakiness_threshold=0.2)
    return MetricsCollector(config=config, metrics_path=str(tmp_path / "forge_metrics.json"))


def _make_result(
    passed: int = 8,
    failed: int = 2,
    skipped: int = 0,
    duration: float = 10.0,
    flaky_tests: list | None = None,
) -> RunResult:
    total = passed + failed + skipped
    return RunResult(
        total=total,
        passed=passed,
        failed=failed,
        skipped=skipped,
        duration=duration,
        flaky_tests=flaky_tests or [],
    )


class TestMetricsCollector:
    """Tests for the MetricsCollector class."""

    def test_record_run_saves_to_json(self, metrics: MetricsCollector, tmp_path: Path) -> None:
        """test_record_run_saves_to_json: after recording, JSON file is non-empty."""
        result = _make_result()
        metrics.record_run(result)

        json_path = Path(metrics.metrics_path)
        assert json_path.exists()
        data = json.loads(json_path.read_text())
        assert len(data["runs"]) == 1
        assert data["runs"][0]["passed"] == result.passed

    def test_multiple_runs_appended(self, metrics: MetricsCollector) -> None:
        """test_multiple_runs_appended: each record_run adds a new entry."""
        for i in range(5):
            metrics.record_run(_make_result(passed=i, failed=10 - i))

        data = json.loads(Path(metrics.metrics_path).read_text())
        assert len(data["runs"]) == 5

    def test_get_flaky_tests_filters_correctly(self, metrics: MetricsCollector) -> None:
        """test_get_flaky_tests_filters_correctly: only tests above threshold returned."""
        flaky_test = "tests::test_flaky_one"
        stable_test = "tests::test_stable"

        # Record 10 runs: flaky_test appears 5 times (score=0.5), stable_test 1 time (score=0.1)
        for i in range(10):
            flaky = [flaky_test] if i < 5 else []
            if i == 0:
                flaky.append(stable_test)
            metrics.record_run(_make_result(flaky_tests=flaky))

        flaky_list = metrics.get_flaky_tests()
        flaky_ids = [f["test_id"] for f in flaky_list]

        assert flaky_test in flaky_ids
        assert stable_test not in flaky_ids  # 1/10 = 0.1 < 0.2 threshold

    def test_trend_returns_last_n_runs(self, metrics: MetricsCollector) -> None:
        """test_trend_returns_last_n_runs: trend respects the last_n parameter."""
        for i in range(15):
            metrics.record_run(_make_result(passed=i + 1, failed=0))

        trend = metrics.get_trend(last_n_runs=5)
        assert len(trend["runs"]) == 5

    def test_trend_average_pass_rate(self, metrics: MetricsCollector) -> None:
        """test_trend_average_pass_rate: average pass rate is computed correctly."""
        # 2 runs: both have pass_rate = 1.0
        metrics.record_run(_make_result(passed=10, failed=0))
        metrics.record_run(_make_result(passed=10, failed=0))

        trend = metrics.get_trend(last_n_runs=2)
        assert trend["average_pass_rate"] == pytest.approx(1.0)

    def test_generate_summary_health_score(self, metrics: MetricsCollector) -> None:
        """test_generate_summary_health_score: health score is percentage pass rate."""
        # All-pass run → health = 100%
        metrics.record_run(_make_result(passed=10, failed=0))
        summary = metrics.generate_summary()

        assert summary["health_score"] == pytest.approx(100.0)
        assert summary["total_runs"] == 1

    def test_generate_summary_most_failing(self, metrics: MetricsCollector) -> None:
        """test_generate_summary_most_failing: most_failing_tests list is populated."""
        failing = "tests::test_always_fails"
        for _ in range(5):
            metrics.record_run(_make_result(flaky_tests=[failing]))

        summary = metrics.generate_summary()
        assert failing in summary["most_failing_tests"]

    def test_empty_metrics_summary(self, metrics: MetricsCollector) -> None:
        """test_empty_metrics_summary: generate_summary on empty store returns defaults."""
        summary = metrics.generate_summary()
        assert summary["health_score"] == 100.0
        assert summary["total_runs"] == 0
        assert summary["avg_duration"] == 0.0
