"""
Unit tests for SmartRetry — retry logic and flakiness tracking.
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from pytest_forge.core.config import ForgeConfig
from pytest_forge.plugins.retry import SmartRetry


@pytest.fixture
def retry_config() -> ForgeConfig:
    """Minimal config for retry tests."""
    return ForgeConfig(retry_count=3, retry_delay=0.01)


@pytest.fixture
def smart_retry(tmp_path: Path, retry_config: ForgeConfig) -> SmartRetry:
    """SmartRetry with a temporary cache file."""
    cache_file = str(tmp_path / ".forge_retry_cache.json")
    return SmartRetry(config=retry_config, cache_path=cache_file)


class TestSmartRetry:
    """Tests for the SmartRetry class."""

    def test_should_retry_on_timeout(self, smart_retry: SmartRetry) -> None:
        """test_should_retry_on_timeout: returns True for TimeoutError."""
        with patch("pytest_forge.plugins.retry.time.sleep"):
            result = smart_retry.should_retry("test::node_id", TimeoutError("timeout"), attempt=0)
        assert result is True

    def test_should_retry_on_connection_error(self, smart_retry: SmartRetry) -> None:
        """test_should_retry_on_connection_error: returns True for ConnectionError."""
        with patch("pytest_forge.plugins.retry.time.sleep"):
            result = smart_retry.should_retry("test::node_id", ConnectionError("conn"), attempt=0)
        assert result is True

    def test_should_retry_on_assertion_error(self, smart_retry: SmartRetry) -> None:
        """test_should_retry_on_assertion_error: returns True for AssertionError."""
        with patch("pytest_forge.plugins.retry.time.sleep"):
            result = smart_retry.should_retry("test::node_id", AssertionError("assert"), attempt=0)
        assert result is True

    def test_no_retry_on_max_reached(self, smart_retry: SmartRetry) -> None:
        """test_no_retry_on_max_reached: returns False once attempt >= retry_count."""
        result = smart_retry.should_retry(
            "test::node_id", TimeoutError("t"), attempt=smart_retry.config.retry_count
        )
        assert result is False

    def test_no_retry_on_unknown_exception(self, smart_retry: SmartRetry) -> None:
        """test_no_retry_on_unknown_exception: returns False for unlisted exceptions."""
        result = smart_retry.should_retry("test::node_id", ValueError("v"), attempt=0)
        assert result is False

    def test_flakiness_score_calculation(self, smart_retry: SmartRetry) -> None:
        """test_flakiness_score_calculation: score is failures / total_runs."""
        test_id = "tests/unit/test_foo.py::test_bar"
        # Record 4 passes and 1 failure → score = 0.2
        for _ in range(4):
            smart_retry.record_outcome(test_id, passed=True)
        smart_retry.record_outcome(test_id, passed=False)

        score = smart_retry.get_flakiness_score(test_id)
        assert score == pytest.approx(0.2)

    def test_flakiness_score_no_history(self, smart_retry: SmartRetry) -> None:
        """test_flakiness_score_no_history: returns 0.0 for unknown test."""
        score = smart_retry.get_flakiness_score("tests/unknown::test")
        assert score == 0.0

    def test_exponential_backoff(self, smart_retry: SmartRetry) -> None:
        """test_exponential_backoff: sleep delay doubles with each attempt."""
        delays: list = []

        def capture_sleep(seconds: float) -> None:
            delays.append(seconds)

        with patch("pytest_forge.plugins.retry.time.sleep", side_effect=capture_sleep):
            smart_retry.should_retry("t::n", TimeoutError(), attempt=0)
            smart_retry.should_retry("t::n", TimeoutError(), attempt=1)
            smart_retry.should_retry("t::n", TimeoutError(), attempt=2)

        base = smart_retry.config.retry_delay
        assert delays[0] == pytest.approx(base * 1)   # 2**0 = 1
        assert delays[1] == pytest.approx(base * 2)   # 2**1 = 2
        assert delays[2] == pytest.approx(base * 4)   # 2**2 = 4

    def test_cache_persists(self, tmp_path: Path, retry_config: ForgeConfig) -> None:
        """test_cache_persists: retry history is saved to and loaded from JSON."""
        cache_file = str(tmp_path / ".forge_retry_cache.json")
        test_id = "tests::test_something"

        sr1 = SmartRetry(config=retry_config, cache_path=cache_file)
        sr1.record_outcome(test_id, passed=False)
        sr1.record_outcome(test_id, passed=True)

        # Load a new instance from the same file
        sr2 = SmartRetry(config=retry_config, cache_path=cache_file)
        score = sr2.get_flakiness_score(test_id)

        assert score == pytest.approx(0.5)

    def test_mark_flaky(self, smart_retry: SmartRetry) -> None:
        """test_mark_flaky: a marked test is recognised as known-flaky."""
        test_id = "tests::test_known_flaky"
        smart_retry.mark_flaky(test_id)
        assert smart_retry.is_known_flaky(test_id) is True

    def test_history_capped_at_50(self, smart_retry: SmartRetry) -> None:
        """test_history_capped_at_50: history only keeps last 50 entries."""
        test_id = "tests::test_capped"
        for i in range(60):
            smart_retry.record_outcome(test_id, passed=i % 2 == 0)

        history = smart_retry._cache[test_id]
        assert len(history) == 50
