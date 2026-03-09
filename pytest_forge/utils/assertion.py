"""
ForgeAssert: Rich, descriptive assertion helpers for test suites.

All static methods produce clear "expected vs actual" failure messages.
Soft-assert support allows a block of assertions to be collected and
raised together at the end, preventing early-exit on first failure.
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Any, Dict, Generator, List, Optional

import jsonschema


class ForgeAssert:
    """
    Static assertion helpers with descriptive failure messages.

    Soft-assert support is provided via :meth:`soft_assert` and the
    :meth:`all_soft_assertions` context manager.
    """

    # ------------------------------------------------------------------
    # HTTP response assertions
    # ------------------------------------------------------------------

    @staticmethod
    def status_code(response: Any, expected: int) -> None:
        """
        Assert that the HTTP response has the expected status code.

        Args:
            response: An ``httpx.Response`` object (or any object with a
                      ``.status_code`` attribute).
            expected: The expected HTTP status code.

        Raises:
            AssertionError: With a clear expected/actual message on failure.
        """
        actual: int = response.status_code
        assert actual == expected, (
            f"HTTP status mismatch.\n"
            f"  Expected: {expected}\n"
            f"  Actual:   {actual}\n"
            f"  URL:      {getattr(response, 'url', 'unknown')}"
        )

    @staticmethod
    def json_contains(response: Any, expected_subset: Dict[str, Any]) -> None:
        """
        Assert that the JSON response body contains all key/value pairs in
        *expected_subset* (deep subset check).

        Args:
            response:        An ``httpx.Response`` with a JSON body.
            expected_subset: Dict of key/value pairs that must appear in the
                             response body.

        Raises:
            AssertionError: If any expected key is missing or has the wrong value.
        """
        body: Dict[str, Any] = response.json()
        missing: List[str] = []
        mismatched: List[str] = []

        for key, expected_value in expected_subset.items():
            if key not in body:
                missing.append(key)
            elif body[key] != expected_value:
                mismatched.append(
                    f"  Key '{key}': expected {expected_value!r}, got {body[key]!r}"
                )

        errors: List[str] = []
        if missing:
            errors.append(f"Missing keys: {missing}")
        if mismatched:
            errors.append("Value mismatches:\n" + "\n".join(mismatched))

        if errors:
            raise AssertionError("JSON subset check failed.\n" + "\n".join(errors))

    @staticmethod
    def response_time(response: Any, max_ms: int) -> None:
        """
        Assert that the response was received within *max_ms* milliseconds.

        Args:
            response: An ``httpx.Response`` with an ``elapsed`` attribute.
            max_ms:   Maximum acceptable response time in milliseconds.

        Raises:
            AssertionError: If the elapsed time exceeds *max_ms*.
        """
        import datetime

        elapsed = response.elapsed
        if isinstance(elapsed, datetime.timedelta):
            actual_ms: float = elapsed.total_seconds() * 1000
        else:
            actual_ms = float(elapsed)

        assert actual_ms <= max_ms, (
            f"Response time exceeded limit.\n"
            f"  Expected: <= {max_ms} ms\n"
            f"  Actual:   {actual_ms:.1f} ms"
        )

    @staticmethod
    def schema(response_json: Any, json_schema: Dict[str, Any]) -> None:
        """
        Validate *response_json* against a JSON Schema dict.

        Args:
            response_json: The parsed JSON object to validate.
            json_schema:   A JSON Schema dict (Draft 7 or later).

        Raises:
            AssertionError: Wrapping the jsonschema.ValidationError on failure.
        """
        try:
            jsonschema.validate(instance=response_json, schema=json_schema)
        except jsonschema.ValidationError as exc:
            raise AssertionError(
                f"JSON schema validation failed.\n"
                f"  Path:    {list(exc.absolute_path)}\n"
                f"  Message: {exc.message}"
            ) from exc

    # ------------------------------------------------------------------
    # Soft assertions
    # ------------------------------------------------------------------

    _soft_failures: List[str] = []

    @classmethod
    def soft_assert(cls, condition: bool, message: str) -> None:
        """
        Record a soft assertion failure without raising immediately.

        Call :meth:`all_soft_assertions` (context manager) to have all
        collected failures raised together at the end of the block.

        Args:
            condition: The boolean condition to assert.
            message:   Human-readable failure message stored on failure.
        """
        if not condition:
            cls._soft_failures.append(message)

    @classmethod
    @contextmanager
    def all_soft_assertions(cls) -> Generator[None, None, None]:
        """
        Context manager that collects soft assertion failures and raises
        an ``AssertionError`` summarising all failures at block exit.

        Usage::

            with ForgeAssert.all_soft_assertions():
                ForgeAssert.soft_assert(1 == 1, "1 should equal 1")
                ForgeAssert.soft_assert(2 == 3, "2 should equal 3")
            # Raises AssertionError listing all failures

        Raises:
            AssertionError: If any soft assertions failed during the block.
        """
        cls._soft_failures = []
        try:
            yield
        finally:
            failures = list(cls._soft_failures)
            cls._soft_failures = []
            if failures:
                summary = "\n".join(f"  [{i + 1}] {msg}" for i, msg in enumerate(failures))
                raise AssertionError(
                    f"{len(failures)} soft assertion(s) failed:\n{summary}"
                )
