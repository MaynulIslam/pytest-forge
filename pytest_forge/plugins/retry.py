"""
SmartRetry: Intelligent retry logic with flakiness tracking.

Maintains a JSON cache of per-test failure history, uses exponential
backoff between attempts, and exposes a flakiness score so known-flaky
tests can be surfaced in reports.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Type

from pytest_forge.core.config import ForgeConfig

# Default exception types that trigger a retry
_DEFAULT_RETRY_EXCEPTIONS: Tuple[Type[BaseException], ...] = (
    TimeoutError,
    ConnectionError,
    AssertionError,
)

_CACHE_FILE = ".forge_retry_cache.json"
_MAX_HISTORY = 50  # Keep only the last N run outcomes per test


class SmartRetry:
    """
    Smart retry engine with per-test failure history and flakiness scoring.

    Attributes:
        config:             Active ForgeConfig supplying retry limits and delays.
        retry_exceptions:   Tuple of exception types that should trigger a retry.
        cache_path:         Path to the JSON file storing per-test run history.
    """

    def __init__(
        self,
        config: Optional[ForgeConfig] = None,
        retry_exceptions: Optional[Tuple[Type[BaseException], ...]] = None,
        cache_path: str = _CACHE_FILE,
    ) -> None:
        """
        Initialise the SmartRetry engine.

        Args:
            config:           ForgeConfig instance.  Loaded from env if omitted.
            retry_exceptions: Override the set of exceptions that trigger a retry.
            cache_path:       Path to the JSON retry-history cache file.
        """
        self.config: ForgeConfig = config or ForgeConfig.get_active_config()
        self.retry_exceptions: Tuple[Type[BaseException], ...] = (
            retry_exceptions if retry_exceptions is not None else _DEFAULT_RETRY_EXCEPTIONS
        )
        self.cache_path: Path = Path(cache_path)
        self._cache: Dict[str, List[bool]] = self._load_cache()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def should_retry(self, test_nodeid: str, exception: BaseException, attempt: int = 0) -> bool:
        """
        Decide whether *test_nodeid* should be retried after *exception*.

        Also applies the configured exponential backoff delay before returning.

        Args:
            test_nodeid: The pytest node ID of the failing test.
            exception:   The exception that caused the test to fail.
            attempt:     Current attempt index (0-based).

        Returns:
            ``True`` if the test should be retried; ``False`` otherwise.
        """
        if attempt >= self.config.retry_count:
            return False

        if not isinstance(exception, self.retry_exceptions):
            return False

        # Exponential backoff
        delay: float = self.config.retry_delay * (2 ** attempt)
        time.sleep(delay)
        return True

    def record_outcome(self, test_nodeid: str, passed: bool) -> None:
        """
        Record a single test run outcome in the history cache.

        Args:
            test_nodeid: The pytest node ID of the test.
            passed:      ``True`` if the test passed, ``False`` if it failed.
        """
        history: List[bool] = self._cache.get(test_nodeid, [])
        history.append(passed)

        # Keep only the most recent N outcomes
        if len(history) > _MAX_HISTORY:
            history = history[-_MAX_HISTORY:]

        self._cache[test_nodeid] = history
        self._save_cache()

    def get_flakiness_score(self, test_nodeid: str) -> float:
        """
        Calculate the flakiness score for a test.

        Flakiness = failures / total_runs over the last 50 recorded runs.
        Returns 0.0 if the test has no recorded history.

        Args:
            test_nodeid: The pytest node ID of the test.

        Returns:
            Float in [0.0, 1.0] where 1.0 means always failing.
        """
        history: List[bool] = self._cache.get(test_nodeid, [])
        if not history:
            return 0.0
        failures: int = sum(1 for outcome in history if not outcome)
        return failures / len(history)

    def mark_flaky(self, test_nodeid: str) -> None:
        """
        Flag a test as known-flaky in the cache.

        Stores a special sentinel entry that bumps the flakiness score
        without polluting the Boolean history.

        Args:
            test_nodeid: The pytest node ID to flag.
        """
        # We store the flag alongside the history in the cache under a
        # separate key to keep data structures simple.
        flaky_key: str = f"{test_nodeid}::__flaky__"
        self._cache[flaky_key] = [True]
        self._save_cache()

    def is_known_flaky(self, test_nodeid: str) -> bool:
        """
        Return whether a test has been explicitly flagged as known-flaky.

        Args:
            test_nodeid: The pytest node ID to check.

        Returns:
            ``True`` if the test was previously marked via :meth:`mark_flaky`.
        """
        return f"{test_nodeid}::__flaky__" in self._cache

    # ------------------------------------------------------------------
    # Cache helpers
    # ------------------------------------------------------------------

    def _load_cache(self) -> Dict[str, List[bool]]:
        """
        Load the retry history cache from disk.

        Returns:
            Dictionary mapping test node IDs to lists of Boolean outcomes.
        """
        if not self.cache_path.exists():
            return {}
        try:
            with self.cache_path.open("r", encoding="utf-8") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return {}

    def _save_cache(self) -> None:
        """Persist the current in-memory cache to disk as JSON."""
        with self.cache_path.open("w", encoding="utf-8") as fh:
            json.dump(self._cache, fh, indent=2)
