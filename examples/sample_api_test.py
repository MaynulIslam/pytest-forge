"""
Sample API tests using pytest-forge fixtures.

Demonstrates:
  - `api_client` fixture (ApiClient backed by httpx.AsyncClient)
  - `ForgeAssert.status_code`  — HTTP status assertion with clear message
  - `ForgeAssert.json_contains` — deep JSON subset check
  - `ForgeAssert.schema`        — JSON Schema validation
  - `ForgeAssert.response_time` — response-time SLA assertion
  - `DataFactory.user()`        — realistic fake user data

Run with:
    FORGE_ENV=dev pytest examples/sample_api_test.py -v
"""
from __future__ import annotations

import pytest

from pytest_forge.fixtures.api_client import ApiClient
from pytest_forge.utils.assertion import ForgeAssert
from pytest_forge.utils.data_factory import DataFactory


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_users(api_client: ApiClient) -> None:
    """
    GET /users returns 200 and a non-empty list.

    Uses:
        api_client          — pre-configured async HTTP client
        ForgeAssert.status_code — asserts 200 with a helpful error message
    """
    response = await api_client.get("/users")

    # Assert HTTP 200 with a clear failure message
    ForgeAssert.status_code(response, 200)

    # Assert the response body is a non-empty list
    body = response.json()
    assert isinstance(body, list), f"Expected a list, got {type(body).__name__}"
    assert len(body) > 0, "Expected at least one user in the response"


@pytest.mark.asyncio
async def test_create_user(api_client: ApiClient) -> None:
    """
    POST /users creates a new user and returns 201 with the new resource.

    Uses:
        api_client             — async HTTP client with base URL pre-set
        DataFactory            — generates a realistic fake user payload
        ForgeAssert.status_code   — asserts HTTP 201
        ForgeAssert.json_contains — verifies the response reflects the request
    """
    factory = DataFactory(seed=99)
    user_data = factory.user()

    response = await api_client.post("/users", json={
        "name": user_data["name"],
        "email": user_data["email"],
        "phone": user_data["phone"],
    })

    # Assert the resource was created
    ForgeAssert.status_code(response, 201)

    # Assert the response echoes back the submitted fields
    ForgeAssert.json_contains(response, {
        "name": user_data["name"],
        "email": user_data["email"],
    })


@pytest.mark.asyncio
async def test_response_schema(api_client: ApiClient) -> None:
    """
    GET /users returns a list where each item conforms to the user schema.

    Uses:
        api_client         — async HTTP client
        ForgeAssert.schema — validates the JSON body against a JSON Schema dict
    """
    user_schema = {
        "type": "array",
        "items": {
            "type": "object",
            "required": ["id", "name", "email"],
            "properties": {
                "id":    {"type": "integer"},
                "name":  {"type": "string"},
                "email": {"type": "string", "format": "email"},
            },
            "additionalProperties": True,
        },
    }

    response = await api_client.get("/users")
    ForgeAssert.status_code(response, 200)

    # Validate the full response body against the schema
    ForgeAssert.schema(response.json(), user_schema)


@pytest.mark.asyncio
async def test_response_time(api_client: ApiClient) -> None:
    """
    GET /users responds within 500 ms (SLA assertion).

    Uses:
        api_client                 — async HTTP client
        ForgeAssert.response_time  — asserts elapsed time ≤ max_ms
    """
    response = await api_client.get("/users")
    ForgeAssert.status_code(response, 200)

    # Assert the API responded within the SLA of 500 ms
    ForgeAssert.response_time(response, max_ms=500)
