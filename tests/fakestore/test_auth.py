"""
Tests for the Fake Store API — /auth/login endpoint.

Covers:
  - POST /auth/login with valid credentials  → returns JWT token
  - POST /auth/login with wrong password     → returns error
  - POST /auth/login with missing fields     → returns error
  - Token structure validation
  - Response time SLA

Note: The live fakestoreapi.com returns 200 or 201 for a successful login.
"""
from __future__ import annotations

import pytest

from pytest_forge.utils.assertion import ForgeAssert

from tests.fakestore.conftest import SyncApiClient


# ---------------------------------------------------------------------------
# Valid login credentials provided by fakestoreapi.com
# ---------------------------------------------------------------------------

VALID_CREDENTIALS = [
    {"username": "johnd",      "password": "m38rmF$"},
    {"username": "mor_2314",   "password": "83r5^_"},
    {"username": "kevinryan",  "password": "kev02937@"},
]

# The live fakestoreapi.com may return 200 or 201 for a successful login
LOGIN_SUCCESS_CODES = (200, 201)


# ---------------------------------------------------------------------------
# POST /auth/login — happy path
# ---------------------------------------------------------------------------

class TestLoginSuccess:
    """Tests for successful login scenarios."""

    def test_valid_login_returns_200(self, client: SyncApiClient) -> None:
        """POST /auth/login with valid credentials should return HTTP 200 or 201."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        assert response.status_code in LOGIN_SUCCESS_CODES, (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )

    def test_valid_login_returns_token(self, client: SyncApiClient) -> None:
        """POST /auth/login response must contain a 'token' field."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        assert response.status_code in LOGIN_SUCCESS_CODES, (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        body = response.json()
        assert "token" in body, "Response must contain a 'token' key"
        assert body["token"], "Token must not be empty"

    def test_token_is_a_string(self, client: SyncApiClient) -> None:
        """The returned token must be a string (JWT format)."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        assert response.status_code in LOGIN_SUCCESS_CODES, (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        token = response.json().get("token", "")
        assert isinstance(token, str), f"Token should be a string, got {type(token)}"

    def test_token_has_three_jwt_parts(self, client: SyncApiClient) -> None:
        """JWT token must have exactly 3 dot-separated parts (header.payload.signature)."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        assert response.status_code in LOGIN_SUCCESS_CODES, (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        token = response.json()["token"]
        parts = token.split(".")
        assert len(parts) == 3, (
            f"JWT should have 3 parts separated by '.', got {len(parts)} parts"
        )

    def test_multiple_valid_users_can_login(self, client: SyncApiClient) -> None:
        """All known valid users should be able to log in successfully."""
        for creds in VALID_CREDENTIALS:
            response = client.post("/auth/login", json=creds)
            assert response.status_code in LOGIN_SUCCESS_CODES, (
                f"User '{creds['username']}' login failed with {response.status_code}: {response.text}"
            )
            assert "token" in response.json(), (
                f"User '{creds['username']}' did not receive a token"
            )

    def test_login_response_time_under_3_seconds(self, client: SyncApiClient) -> None:
        """POST /auth/login must respond within 3000 ms."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        ForgeAssert.response_time(response, max_ms=3000)

    def test_login_schema(self, client: SyncApiClient) -> None:
        """POST /auth/login response must match the expected schema."""
        schema = {
            "type": "object",
            "required": ["token"],
            "properties": {
                "token": {"type": "string"},
            },
        }
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "83r5^_",
        })
        assert response.status_code in LOGIN_SUCCESS_CODES, (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        ForgeAssert.schema(response.json(), schema)


# ---------------------------------------------------------------------------
# POST /auth/login — invalid credentials
# ---------------------------------------------------------------------------

class TestLoginFailure:
    """Tests for invalid login scenarios."""

    def test_wrong_password_is_rejected(self, client: SyncApiClient) -> None:
        """POST /auth/login with wrong password should NOT return 200 or 201."""
        response = client.post("/auth/login", json={
            "username": "mor_2314",
            "password": "WRONG_PASSWORD",
        })
        # Fake Store API returns 401 for bad credentials
        assert response.status_code not in LOGIN_SUCCESS_CODES, (
            "Wrong password should not result in a successful login"
        )

    def test_nonexistent_user_is_rejected(self, client: SyncApiClient) -> None:
        """POST /auth/login with unknown username should NOT return 200 or 201."""
        response = client.post("/auth/login", json={
            "username": "ghost_user_99999",
            "password": "doesNotExist",
        })
        assert response.status_code not in LOGIN_SUCCESS_CODES, (
            "Non-existent user should not receive a token"
        )

    def test_empty_credentials_rejected(self, client: SyncApiClient) -> None:
        """POST /auth/login with empty strings should NOT return 200 or 201."""
        response = client.post("/auth/login", json={
            "username": "",
            "password": "",
        })
        assert response.status_code not in LOGIN_SUCCESS_CODES, (
            "Empty credentials should be rejected"
        )


# ---------------------------------------------------------------------------
# Token re-use
# ---------------------------------------------------------------------------

class TestTokenReuse:
    """Tests that verify the auth token works correctly across requests."""

    def test_token_is_consistent_per_user(self, client: SyncApiClient) -> None:
        """Same credentials should return a non-empty token every time."""
        creds = {"username": "mor_2314", "password": "83r5^_"}

        r1 = client.post("/auth/login", json=creds)
        r2 = client.post("/auth/login", json=creds)

        assert r1.status_code in LOGIN_SUCCESS_CODES, (
            f"First login failed with {r1.status_code}: {r1.text}"
        )
        assert r2.status_code in LOGIN_SUCCESS_CODES, (
            f"Second login failed with {r2.status_code}: {r2.text}"
        )

        # Both responses must contain a token
        assert r1.json()["token"], "First login token should not be empty"
        assert r2.json()["token"], "Second login token should not be empty"

    def test_auth_token_fixture_is_valid(self, auth_token: str) -> None:
        """The session-scoped auth_token fixture must be a valid JWT."""
        assert auth_token, "Auth token fixture must not be empty"
        parts = auth_token.split(".")
        assert len(parts) == 3, "Auth token fixture must be a valid JWT"
