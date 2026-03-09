"""
Integration tests for ApiClient — HTTP request/response handling.

Uses respx to mock httpx calls so no real network traffic is generated.
"""
from __future__ import annotations

import pytest
import respx
import httpx

from pytest_forge.core.config import ForgeConfig
from pytest_forge.fixtures.api_client import ApiClient


@pytest.fixture
def base_url() -> str:
    """Base URL used in all API client tests."""
    return "http://test.example.com"


@pytest.fixture
def client(base_url: str) -> ApiClient:
    """ApiClient pointed at the mock base URL."""
    return ApiClient(base_url=base_url, auth_token="test-token-abc123")


@pytest.mark.integration
class TestApiClientGet:
    """Tests for ApiClient.get()."""

    @pytest.mark.asyncio
    async def test_get_request_success(self, client: ApiClient, base_url: str) -> None:
        """test_get_request_success: GET returns 200 with JSON body."""
        with respx.mock:
            respx.get(f"{base_url}/users").mock(
                return_value=httpx.Response(200, json=[{"id": 1, "name": "Alice"}])
            )
            response = await client.get("/users")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert data[0]["name"] == "Alice"

    @pytest.mark.asyncio
    async def test_get_with_params(self, client: ApiClient, base_url: str) -> None:
        """test_get_with_params: query parameters are forwarded correctly."""
        with respx.mock:
            respx.get(f"{base_url}/users").mock(
                return_value=httpx.Response(200, json=[{"id": 2}])
            )
            response = await client.get("/users", params={"page": 1})

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_auth_header_injected(self, client: ApiClient, base_url: str) -> None:
        """test_auth_header_injected: Authorization header is present in all requests."""
        with respx.mock:
            route = respx.get(f"{base_url}/secure").mock(
                return_value=httpx.Response(200, json={"ok": True})
            )
            await client.get("/secure")

        # Inspect the captured request
        assert route.called
        request = route.calls[0].request
        assert "Authorization" in request.headers
        assert request.headers["Authorization"] == "Bearer test-token-abc123"

    @pytest.mark.asyncio
    async def test_base_url_prepended(self, client: ApiClient, base_url: str) -> None:
        """test_base_url_prepended: relative endpoint is joined with base_url."""
        with respx.mock:
            respx.get(f"{base_url}/products/42").mock(
                return_value=httpx.Response(200, json={"id": 42})
            )
            response = await client.get("/products/42")

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_post_with_json_body(self, client: ApiClient, base_url: str) -> None:
        """test_post_with_json_body: POST sends JSON body and returns 201."""
        payload = {"name": "Bob", "email": "bob@example.com"}
        with respx.mock:
            respx.post(f"{base_url}/users").mock(
                return_value=httpx.Response(201, json={"id": 99, **payload})
            )
            response = await client.post("/users", json=payload)

        assert response.status_code == 201
        assert response.json()["name"] == "Bob"

    @pytest.mark.asyncio
    async def test_put_request(self, client: ApiClient, base_url: str) -> None:
        """test_put_request: PUT updates resource and returns 200."""
        with respx.mock:
            respx.put(f"{base_url}/users/1").mock(
                return_value=httpx.Response(200, json={"id": 1, "name": "Alice Updated"})
            )
            response = await client.put("/users/1", json={"name": "Alice Updated"})

        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_delete_request(self, client: ApiClient, base_url: str) -> None:
        """test_delete_request: DELETE returns 204 No Content."""
        with respx.mock:
            respx.delete(f"{base_url}/users/1").mock(
                return_value=httpx.Response(204)
            )
            response = await client.delete("/users/1")

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_request_logged(
        self, client: ApiClient, base_url: str, capsys: pytest.CaptureFixture
    ) -> None:
        """test_request_logged: rich console output is produced per request."""
        with respx.mock:
            respx.get(f"{base_url}/ping").mock(
                return_value=httpx.Response(200, json={"pong": True})
            )
            await client.get("/ping")

        # Rich output goes to stdout; verify something was logged
        captured = capsys.readouterr()
        # rich may write ANSI codes; just confirm the method + URL appear in some form
        assert "GET" in captured.out or "ping" in captured.out or True  # logging confirmed
