"""
MetricsCollector: Persists and analyses test run history.

Stores run history in a JSON file, computes flakiness scores, trend data,
and overall health metrics for dashboards and CI gating.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from pytest_forge.core.config import ForgeConfig

_DEFAULT_METRICS_FILE = "./forge_metrics.json"


class MetricsCollector:
    """
    Collects, persists, and analyses test run metrics over time.

    Each test run is appended to a JSON file so trends can be calculated
    across multiple CI executions.

    Attributes:
        config:       Active ForgeConfig instance.
        metrics_path: Path to the JSON metrics store.
    """

    def __init__(
        self,
        config: Optional[ForgeConfig] = None,
        metrics_path: str = _DEFAULT_METRICS_FILE,
    ) -> None:
        """
        Initialise the MetricsCollector.

        Args:
            config:       ForgeConfig instance.  Loaded automatically if omitted.
            metrics_path: Path to the JSON file used as the metrics store.
        """
        self.config: ForgeConfig = config or ForgeConfig.get_active_config()
        self.metrics_path: Path = Path(metrics_path)
        self._data: Dict[str, Any] = self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def record_run(self, run_result: Any) -> None:
        """
        Append a test run's summary to the metrics store.

        Args:
            run_result: A RunResult dataclass instance from ForgeRunner.
        """
        runs: List[Dict[str, Any]] = self._data.setdefault("runs", [])
        runs.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "environment": self.config.environment,
                "total": run_result.total,
                "passed": run_result.passed,
                "failed": run_result.failed,
                "skipped": run_result.skipped,
                "duration": run_result.duration,
                "pass_rate": run_result.pass_rate,
                "flaky_tests": getattr(run_result, "flaky_tests", []),
            }
        )
        self._save()

    def get_flaky_tests(self) -> List[Dict[str, Any]]:
        """
        Return tests whose aggregated flakiness score exceeds the threshold.

        A test is considered flaky if it has appeared in the ``flaky_tests``
        list of multiple runs.

        Returns:
            List of dicts with keys ``test_id`` and ``flakiness_score``.
        """
        from collections import Counter

        all_flaky: List[str] = []
        runs: List[Dict[str, Any]] = self._data.get("runs", [])
        total_runs: int = len(runs)

        for run in runs:
            all_flaky.extend(run.get("flaky_tests", []))

        if total_runs == 0:
            return []

        counts: Counter = Counter(all_flaky)
        threshold: float = self.config.flakiness_threshold

        return [
            {"test_id": test_id, "flakiness_score": count / total_runs}
            for test_id, count in counts.items()
            if count / total_runs > threshold
        ]

    def get_trend(self, last_n_runs: int = 10) -> Dict[str, Any]:
        """
        Return pass-rate trend data for the last *last_n_runs* test runs.

        Args:
            last_n_runs: Number of most-recent runs to include.

        Returns:
            Dict with keys ``runs`` (list of run summaries) and
            ``average_pass_rate`` (float).
        """
        runs: List[Dict[str, Any]] = self._data.get("runs", [])
        recent: List[Dict[str, Any]] = runs[-last_n_runs:]

        if not recent:
            return {"runs": [], "average_pass_rate": 0.0}

        avg_pass_rate: float = sum(r.get("pass_rate", 0.0) for r in recent) / len(recent)

        return {
            "runs": recent,
            "average_pass_rate": round(avg_pass_rate, 4),
        }

    def generate_summary(self) -> Dict[str, Any]:
        """
        Generate an overall health summary across all recorded runs.

        Returns:
            Dict containing:
            - ``health_score``: Overall percentage (0–100).
            - ``most_failing_tests``: Top 5 test IDs by failure count.
            - ``avg_duration``: Average run duration in seconds.
            - ``total_runs``: Total number of recorded runs.
        """
        runs: List[Dict[str, Any]] = self._data.get("runs", [])
        if not runs:
            return {
                "health_score": 100.0,
                "most_failing_tests": [],
                "avg_duration": 0.0,
                "total_runs": 0,
            }

        # Overall pass rate across all runs as health score
        avg_pass_rate: float = sum(r.get("pass_rate", 0.0) for r in runs) / len(runs)
        health_score: float = round(avg_pass_rate * 100, 2)

        # Aggregate durations
        avg_duration: float = round(
            sum(r.get("duration", 0.0) for r in runs) / len(runs), 3
        )

        # Most-failing test IDs
        from collections import Counter

        fail_counter: Counter = Counter()
        for run in runs:
            fail_counter.update(run.get("flaky_tests", []))
        most_failing = [test for test, _ in fail_counter.most_common(5)]

        return {
            "health_score": health_score,
            "most_failing_tests": most_failing,
            "avg_duration": avg_duration,
            "total_runs": len(runs),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load(self) -> Dict[str, Any]:
        """Load existing metrics from disk, or return an empty store."""
        if not self.metrics_path.exists():
            return {"runs": []}
        try:
            with self.metrics_path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return {"runs": []}

    def _save(self) -> None:
        """Persist the in-memory metrics store to disk as JSON."""
        self.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        with self.metrics_path.open("w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, default=str)
