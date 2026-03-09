"""
ApiClient fixture for pytest-forge.

Provides an async-capable HTTP client pre-configured with the base URL,
auth token, and rich request/response logging.
"""
from __future__ import annotations

import os
from typing import Any, Dict, Generator, Optional

import httpx
import pytest
from rich.console import Console

from pytest_forge.core.config import ForgeConfig

console = Console()


class ApiClient:
    """
    Async-friendly HTTP client built on top of ``httpx.AsyncClient``.

    Automatically prepends the configured base URL, injects the auth token
    from the ``FORGE_API_TOKEN`` environment variable or the ``auth_token``
    constructor argument, and logs every request/response with rich colours.

    Attributes:
        base_url:   Base URL prepended to every relative endpoint.
        auth_token: Bearer token injected in the ``Authorization`` header.
        client:     Underlying ``httpx.AsyncClient`` instance.
    """

    def __init__(
        self,
        base_url: str,
        auth_token: Optional[str] = None,
        timeout: float = 30.0,
    ) -> None:
        """
        Initialise the ApiClient.

        Args:
            base_url:   Base URL for all requests.
            auth_token: Optional bearer token.  Falls back to the
                        ``FORGE_API_TOKEN`` environment variable.
            timeout:    Request timeout in seconds.
        """
        self.base_url: str = base_url.rstrip("/")
        self.auth_token: Optional[str] = auth_token or os.environ.get("FORGE_API_TOKEN")
        self._timeout: float = timeout
        self.client: httpx.AsyncClient = self._build_client()

    # ------------------------------------------------------------------
    # HTTP methods
    # ------------------------------------------------------------------

    async def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """
        Perform an HTTP GET request.

        Args:
            endpoint: Relative path (e.g. ``"/users"``).
            params:   Optional query parameters.
            headers:  Optional extra headers merged with defaults.

        Returns:
            The ``httpx.Response`` object.
        """
        url = self._url(endpoint)
        merged_headers = self._headers(headers)
        self._log_request("GET", url, params=params)
        response = await self.client.get(url, params=params, headers=merged_headers)
        self._log_response(response)
        return response

    async def post(
        self,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """
        Perform an HTTP POST request.

        Args:
            endpoint: Relative path.
            json:     Request body serialised as JSON.
            headers:  Optional extra headers.

        Returns:
            The ``httpx.Response`` object.
        """
        url = self._url(endpoint)
        merged_headers = self._headers(headers)
        self._log_request("POST", url, body=json)
        response = await self.client.post(url, json=json, headers=merged_headers)
        self._log_response(response)
        return response

    async def put(
        self,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """
        Perform an HTTP PUT request.

        Args:
            endpoint: Relative path.
            json:     Request body serialised as JSON.
            headers:  Optional extra headers.

        Returns:
            The ``httpx.Response`` object.
        """
        url = self._url(endpoint)
        merged_headers = self._headers(headers)
        self._log_request("PUT", url, body=json)
        response = await self.client.put(url, json=json, headers=merged_headers)
        self._log_response(response)
        return response

    async def delete(
        self,
        endpoint: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        """
        Perform an HTTP DELETE request.

        Args:
            endpoint: Relative path.
            headers:  Optional extra headers.

        Returns:
            The ``httpx.Response`` object.
        """
        url = self._url(endpoint)
        merged_headers = self._headers(headers)
        self._log_request("DELETE", url)
        response = await self.client.delete(url, headers=merged_headers)
        self._log_response(response)
        return response

    async def aclose(self) -> None:
        """Close the underlying httpx client and release connections."""
        await self.client.aclose()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_client(self) -> httpx.AsyncClient:
        """Build and return the underlying async HTTP client."""
        return httpx.AsyncClient(timeout=self._timeout)

    def _url(self, endpoint: str) -> str:
        """Prepend base_url to a relative endpoint path."""
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Merge default auth headers with any caller-supplied extras."""
        headers: Dict[str, str] = {}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        if extra:
            headers.update(extra)
        return headers

    def _log_request(
        self,
        method: str,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        body: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log the outgoing request to the rich console."""
        console.print(f"[cyan]→ {method}[/cyan] [bold]{url}[/bold]", end="")
        if params:
            console.print(f" params={params}", end="")
        if body:
            console.print(f" body={body}", end="")
        console.print()

    def _log_response(self, response: httpx.Response) -> None:
        """Log the incoming response status to the rich console."""
        colour = "green" if response.is_success else "red"
        console.print(
            f"[{colour}]← {response.status_code} {response.reason_phrase}[/{colour}]"
        )


# ---------------------------------------------------------------------------
# pytest fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def api_client(forge_config: ForgeConfig) -> Generator[ApiClient, None, None]:
    """
    Function-scoped ApiClient fixture.

    Yields an ApiClient pre-configured with the base URL and any token
    found in FORGE_API_TOKEN.  The client session is closed after the test.

    Args:
        forge_config: Active ForgeConfig injected by pytest.

    Yields:
        A ready-to-use :class:`ApiClient` instance.
    """
    import asyncio

    client = ApiClient(
        base_url=forge_config.base_url,
        timeout=forge_config.timeout / 1000,  # convert ms → seconds
    )
    yield client
    asyncio.get_event_loop().run_until_complete(client.aclose())


@pytest.fixture(scope="session")
def forge_config() -> ForgeConfig:  # type: ignore[misc]
    """Session-scoped ForgeConfig (re-declared for standalone fixture files)."""
    return ForgeConfig.get_active_config()
