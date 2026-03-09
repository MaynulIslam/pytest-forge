"""
WaitUtils: Polling utilities for test synchronisation.

Provides a unified interface for waiting on conditions across the UI
(Playwright), HTTP APIs, and database queries — all with configurable
timeouts and descriptive error messages.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional


class WaitUtils:
    """
    Collection of polling helpers that wait until a condition is satisfied.

    All methods raise ``TimeoutError`` with a descriptive message when the
    condition is not met within the specified timeout window.
    """

    # ------------------------------------------------------------------
    # Generic polling
    # ------------------------------------------------------------------

    @staticmethod
    def until(
        condition_fn: Callable[[], bool],
        timeout: float = 30.0,
        interval: float = 0.5,
        message: str = "",
    ) -> None:
        """
        Poll *condition_fn* until it returns ``True`` or *timeout* elapses.

        Args:
            condition_fn: A zero-argument callable that returns a boolean.
            timeout:      Maximum seconds to wait before raising.
            interval:     Seconds between polls.
            message:      Custom error message appended to the TimeoutError.

        Raises:
            TimeoutError: If *condition_fn* does not return ``True`` in time.
        """
        deadline: float = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                if condition_fn():
                    return
            except Exception:
                pass
            time.sleep(interval)

        error_msg = f"Condition not met within {timeout}s."
        if message:
            error_msg += f" Details: {message}"
        raise TimeoutError(error_msg)

    # ------------------------------------------------------------------
    # Playwright helpers
    # ------------------------------------------------------------------

    @staticmethod
    def until_element_visible(
        page: Any,
        selector: str,
        timeout: float = 30.0,
    ) -> None:
        """
        Wait until a CSS/XPath selector becomes visible on the Playwright page.

        Args:
            page:     A Playwright ``Page`` object.
            selector: CSS or XPath selector string.
            timeout:  Maximum seconds to wait.

        Raises:
            TimeoutError: If the element is not visible within *timeout*.
        """
        # Playwright uses milliseconds internally
        try:
            page.wait_for_selector(selector, state="visible", timeout=timeout * 1000)
        except Exception as exc:
            raise TimeoutError(
                f"Element '{selector}' did not become visible within {timeout}s."
            ) from exc

    # ------------------------------------------------------------------
    # HTTP readiness
    # ------------------------------------------------------------------

    @staticmethod
    def until_api_ready(
        url: str,
        timeout: float = 60.0,
        expected_status: int = 200,
    ) -> None:
        """
        Poll an HTTP endpoint until it responds with *expected_status*.

        Args:
            url:             Full URL to poll.
            timeout:         Maximum seconds to wait.
            expected_status: HTTP status code considered "ready".

        Raises:
            TimeoutError: If the endpoint is not ready within *timeout*.
        """
        import httpx

        deadline: float = time.monotonic() + timeout
        last_error: Optional[Exception] = None

        while time.monotonic() < deadline:
            try:
                response = httpx.get(url, timeout=5.0)
                if response.status_code == expected_status:
                    return
            except Exception as exc:
                last_error = exc
            time.sleep(1.0)

        msg = f"API at {url!r} did not return {expected_status} within {timeout}s."
        if last_error:
            msg += f" Last error: {last_error}"
        raise TimeoutError(msg)

    # ------------------------------------------------------------------
    # Database readiness
    # ------------------------------------------------------------------

    @staticmethod
    def until_db_record_exists(
        db_session: Any,
        table: str,
        conditions: Dict[str, Any],
        timeout: float = 30.0,
    ) -> None:
        """
        Poll a database table until a row matching *conditions* is found.

        Args:
            db_session: A ``DatabaseFixture`` or raw SQLAlchemy session.
            table:      Table name (unquoted).
            conditions: Column → value mapping for the WHERE clause.
            timeout:    Maximum seconds to wait.

        Raises:
            TimeoutError: If the record does not appear within *timeout*.
        """
        from sqlalchemy import text

        where = " AND ".join(f"{col} = :{col}" for col in conditions)
        sql = f"SELECT 1 FROM {table} WHERE {where} LIMIT 1"

        def _check() -> bool:
            session = getattr(db_session, "session", db_session)
            result = session.execute(text(sql), conditions)
            return result.fetchone() is not None

        try:
            WaitUtils.until(
                _check,
                timeout=timeout,
                message=f"Record not found in {table!r} with conditions {conditions}",
            )
        except TimeoutError:
            raise TimeoutError(
                f"No record matching {conditions} found in table '{table}' within {timeout}s."
            )
