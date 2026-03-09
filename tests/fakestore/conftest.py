"""
Shared fixtures for Fake Store API tests.

Provides a synchronous SyncApiClient wrapping httpx.Client pointed at
https://fakestoreapi.com. No async, no event loop — plain synchronous calls.
"""
from __future__ import annotations

import httpx
import pytest

from pytest_forge.core.config import ForgeConfig
from pytest_forge.utils.assertion import ForgeAssert


# ---------------------------------------------------------------------------
# Synchronous API Client
# ---------------------------------------------------------------------------

class SyncApiClient:
    """Simple synchronous HTTP client wrapping httpx.Client."""

    def __init__(self, base_url: str, auth_token: str | None = None, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.auth_token = auth_token
        self._client = httpx.Client(timeout=timeout)

    def get(self, endpoint: str, params=None, headers=None) -> httpx.Response:
        return self._client.get(self._url(endpoint), params=params, headers=self._headers(headers))

    def post(self, endpoint: str, json=None, headers=None) -> httpx.Response:
        return self._client.post(self._url(endpoint), json=json, headers=self._headers(headers))

    def put(self, endpoint: str, json=None, headers=None) -> httpx.Response:
        return self._client.put(self._url(endpoint), json=json, headers=self._headers(headers))

    def delete(self, endpoint: str, headers=None) -> httpx.Response:
        return self._client.delete(self._url(endpoint), headers=self._headers(headers))

    def _url(self, endpoint: str) -> str:
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def _headers(self, extra=None) -> dict:
        h: dict = {}
        if self.auth_token:
            h["Authorization"] = f"Bearer {self.auth_token}"
        if extra:
            h.update(extra)
        return h


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def fakestore_config() -> ForgeConfig:
    """Session-scoped config pointing at fakestoreapi.com."""
    return ForgeConfig(
        base_url="https://fakestoreapi.com",
        environment="dev",
        parallel_workers=1,
        retry_count=2,
        retry_delay=1.0,
        timeout=30000,
    )


# ---------------------------------------------------------------------------
# Unauthenticated client
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def client(fakestore_config: ForgeConfig) -> SyncApiClient:
    """
    Session-scoped SyncApiClient for fakestoreapi.com.
    No auth token by default — tests that need auth use auth_client.
    """
    return SyncApiClient(
        base_url=fakestore_config.base_url,
        timeout=30.0,
    )


# ---------------------------------------------------------------------------
# Auth token — fetched synchronously once at session start
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def auth_token(fakestore_config: ForgeConfig) -> str:
    """
    Obtain a JWT token from POST /auth/login once per session.

    Returns:
        JWT token string.
    """
    response = httpx.post(
        f"{fakestore_config.base_url}/auth/login",
        json={"username": "mor_2314", "password": "83r5^_"},
        timeout=30.0,
    )
    # The live fakestoreapi.com returns 200 or 201 for a successful login
    assert response.status_code in (200, 201), f"Login failed: {response.text}"
    return response.json()["token"]


# ---------------------------------------------------------------------------
# Authenticated client
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def auth_client(fakestore_config: ForgeConfig, auth_token: str) -> SyncApiClient:
    """
    Session-scoped SyncApiClient with the JWT token pre-injected.

    Args:
        fakestore_config: Active config.
        auth_token:       Valid JWT from the login endpoint.

    Returns:
        SyncApiClient with Authorization header set.
    """
    return SyncApiClient(
        base_url=fakestore_config.base_url,
        auth_token=auth_token,
        timeout=30.0,
    )
