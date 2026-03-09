"""
Unit tests for ForgeAssert — assertion helpers and soft-assert support.
"""
from __future__ import annotations

import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from pytest_forge.utils.assertion import ForgeAssert


def _make_response(
    status_code: int = 200,
    body: dict | None = None,
    elapsed_ms: float = 100.0,
    url: str = "http://example.com/api",
) -> MagicMock:
    """Build a mock httpx.Response-like object."""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = body or {}
    resp.url = url
    resp.elapsed = datetime.timedelta(milliseconds=elapsed_ms)
    resp.is_success = 200 <= status_code < 300
    resp.reason_phrase = "OK" if status_code == 200 else "Error"
    return resp


class TestStatusCode:
    """Tests for ForgeAssert.status_code."""

    def test_status_code_passes(self) -> None:
        """test_status_code_passes: no exception raised when codes match."""
        resp = _make_response(status_code=200)
        ForgeAssert.status_code(resp, 200)  # should not raise

    def test_status_code_fails_with_message(self) -> None:
        """test_status_code_fails_with_message: AssertionError includes expected/actual."""
        resp = _make_response(status_code=404)
        with pytest.raises(AssertionError) as exc_info:
            ForgeAssert.status_code(resp, 200)

        error_msg = str(exc_info.value)
        assert "Expected" in error_msg
        assert "200" in error_msg
        assert "404" in error_msg

    def test_status_code_201(self) -> None:
        """test_status_code_201: assertion passes for 201 Created."""
        resp = _make_response(status_code=201)
        ForgeAssert.status_code(resp, 201)


class TestJsonContains:
    """Tests for ForgeAssert.json_contains."""

    def test_json_contains_subset(self) -> None:
        """test_json_contains_subset: passes when body contains all expected keys."""
        resp = _make_response(body={"id": 1, "name": "Alice", "role": "admin"})
        ForgeAssert.json_contains(resp, {"id": 1, "name": "Alice"})

    def test_json_contains_fails_on_missing_key(self) -> None:
        """test_json_contains_fails_on_missing_key: raises when key absent."""
        resp = _make_response(body={"id": 1})
        with pytest.raises(AssertionError) as exc_info:
            ForgeAssert.json_contains(resp, {"id": 1, "name": "Alice"})
        assert "Missing keys" in str(exc_info.value)

    def test_json_contains_fails_on_wrong_value(self) -> None:
        """test_json_contains_fails_on_wrong_value: raises when value mismatches."""
        resp = _make_response(body={"id": 1, "name": "Bob"})
        with pytest.raises(AssertionError) as exc_info:
            ForgeAssert.json_contains(resp, {"name": "Alice"})
        assert "Value mismatches" in str(exc_info.value)


class TestResponseTime:
    """Tests for ForgeAssert.response_time."""

    def test_response_time_within_limit(self) -> None:
        """test_response_time_within_limit: no exception when elapsed < max_ms."""
        resp = _make_response(elapsed_ms=50.0)
        ForgeAssert.response_time(resp, max_ms=200)

    def test_response_time_exceeded(self) -> None:
        """test_response_time_exceeded: AssertionError with expected/actual."""
        resp = _make_response(elapsed_ms=500.0)
        with pytest.raises(AssertionError) as exc_info:
            ForgeAssert.response_time(resp, max_ms=200)

        error_msg = str(exc_info.value)
        assert "200 ms" in error_msg
        assert "500" in error_msg

    def test_response_time_exactly_at_limit(self) -> None:
        """test_response_time_exactly_at_limit: passes when elapsed == max_ms."""
        resp = _make_response(elapsed_ms=200.0)
        ForgeAssert.response_time(resp, max_ms=200)


class TestSchema:
    """Tests for ForgeAssert.schema."""

    def test_schema_validation_passes(self) -> None:
        """test_schema_validation_passes: no exception for valid JSON against schema."""
        json_schema = {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "name": {"type": "string"},
            },
            "required": ["id", "name"],
        }
        data = {"id": 1, "name": "Alice"}
        ForgeAssert.schema(data, json_schema)  # should not raise

    def test_schema_validation_fails(self) -> None:
        """test_schema_validation_fails: AssertionError when data violates schema."""
        json_schema = {
            "type": "object",
            "properties": {"id": {"type": "integer"}},
            "required": ["id"],
        }
        data = {"id": "not-an-integer"}
        with pytest.raises(AssertionError) as exc_info:
            ForgeAssert.schema(data, json_schema)
        assert "schema validation failed" in str(exc_info.value).lower()


class TestSoftAssert:
    """Tests for ForgeAssert.soft_assert and all_soft_assertions."""

    def test_soft_assert_collects_failures(self) -> None:
        """test_soft_assert_collects_failures: multiple failures raised together."""
        with pytest.raises(AssertionError) as exc_info:
            with ForgeAssert.all_soft_assertions():
                ForgeAssert.soft_assert(1 == 1, "1 equals 1")
                ForgeAssert.soft_assert(2 == 3, "2 should equal 3")
                ForgeAssert.soft_assert(False, "always false")

        error_msg = str(exc_info.value)
        assert "2 soft assertion" in error_msg
        assert "2 should equal 3" in error_msg
        assert "always false" in error_msg

    def test_soft_assert_no_failures_passes(self) -> None:
        """test_soft_assert_no_failures_passes: no exception if all conditions True."""
        with ForgeAssert.all_soft_assertions():
            ForgeAssert.soft_assert(True, "always true")
            ForgeAssert.soft_assert(1 + 1 == 2, "basic math")

    def test_soft_assert_failure_count(self) -> None:
        """test_soft_assert_failure_count: message lists all N failures."""
        with pytest.raises(AssertionError) as exc_info:
            with ForgeAssert.all_soft_assertions():
                for i in range(4):
                    ForgeAssert.soft_assert(False, f"failure {i}")

        assert "4 soft assertion" in str(exc_info.value)
