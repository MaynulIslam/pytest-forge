"""
Tests for the Fake Store API — /carts endpoints.

Covers:
  - GET    /carts          → all carts
  - GET    /carts/{id}     → single cart
  - GET    /carts?limit=N  → limited carts
  - GET    /carts?startdate=&enddate= → date-range filter
  - GET    /carts/user/{userId} → carts for a specific user
  - POST   /carts          → create a new cart
  - PUT    /carts/{id}     → update a cart
  - DELETE /carts/{id}     → delete a cart
"""
from __future__ import annotations

import pytest

from pytest_forge.utils.assertion import ForgeAssert

from tests.fakestore.conftest import SyncApiClient


# ---------------------------------------------------------------------------
# JSON Schemas
# ---------------------------------------------------------------------------

PRODUCT_IN_CART_SCHEMA = {
    "type": "object",
    "required": ["productId", "quantity"],
    "properties": {
        "productId": {"type": "integer"},
        "quantity":  {"type": "integer"},
    },
}

CART_SCHEMA = {
    "type": "object",
    "required": ["id", "userId", "date", "products"],
    "properties": {
        "id":       {"type": "integer"},
        "userId":   {"type": "integer"},
        "date":     {"type": "string"},
        "products": {
            "type": "array",
            "items": PRODUCT_IN_CART_SCHEMA,
        },
    },
}

CARTS_LIST_SCHEMA = {
    "type": "array",
    "items": CART_SCHEMA,
}


# ---------------------------------------------------------------------------
# GET /carts
# ---------------------------------------------------------------------------

class TestGetAllCarts:
    """Tests for GET /carts."""

    def test_returns_200(self, client: SyncApiClient) -> None:
        """GET /carts should return HTTP 200."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)

    def test_returns_list_of_7_carts(self, client: SyncApiClient) -> None:
        """GET /carts should return exactly 7 carts."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert isinstance(body, list), "Response should be a list"
        assert len(body) == 7, f"Expected 7 carts, got {len(body)}"

    def test_each_cart_matches_schema(self, client: SyncApiClient) -> None:
        """Every cart in GET /carts must match the cart schema."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), CARTS_LIST_SCHEMA)

    def test_response_time_under_3_seconds(self, client: SyncApiClient) -> None:
        """GET /carts must respond within 3000 ms."""
        response = client.get("/carts")
        ForgeAssert.response_time(response, max_ms=3000)

    def test_all_carts_have_products(self, client: SyncApiClient) -> None:
        """Every cart must contain at least one product."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)
        for cart in response.json():
            assert len(cart["products"]) > 0, (
                f"Cart ID {cart['id']} has no products"
            )

    def test_all_carts_have_unique_ids(self, client: SyncApiClient) -> None:
        """All cart IDs must be unique."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)
        ids = [c["id"] for c in response.json()]
        assert len(ids) == len(set(ids)), "Duplicate cart IDs found!"

    def test_all_product_quantities_are_positive(self, client: SyncApiClient) -> None:
        """Every product quantity in every cart must be greater than 0."""
        response = client.get("/carts")
        ForgeAssert.status_code(response, 200)
        for cart in response.json():
            for item in cart["products"]:
                assert item["quantity"] > 0, (
                    f"Cart {cart['id']} has item with quantity={item['quantity']}"
                )


# ---------------------------------------------------------------------------
# GET /carts?limit=N
# ---------------------------------------------------------------------------

class TestGetCartsWithLimit:
    """Tests for GET /carts?limit=N."""

    def test_limit_3_returns_3_carts(self, client: SyncApiClient) -> None:
        """GET /carts?limit=3 should return exactly 3 carts."""
        response = client.get("/carts", params={"limit": 3})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 3

    def test_limit_1_returns_1_cart(self, client: SyncApiClient) -> None:
        """GET /carts?limit=1 should return exactly 1 cart."""
        response = client.get("/carts", params={"limit": 1})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 1

    def test_limit_5_returns_5_carts(self, client: SyncApiClient) -> None:
        """GET /carts?limit=5 should return exactly 5 carts."""
        response = client.get("/carts", params={"limit": 5})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 5


# ---------------------------------------------------------------------------
# GET /carts/{id}
# ---------------------------------------------------------------------------

class TestGetSingleCart:
    """Tests for GET /carts/{id}."""

    def test_get_cart_1_returns_200(self, client: SyncApiClient) -> None:
        """GET /carts/1 should return HTTP 200."""
        response = client.get("/carts/1")
        ForgeAssert.status_code(response, 200)

    def test_get_cart_1_correct_id(self, client: SyncApiClient) -> None:
        """GET /carts/1 should return cart with id=1."""
        response = client.get("/carts/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"id": 1})

    def test_get_cart_matches_schema(self, client: SyncApiClient) -> None:
        """GET /carts/1 response must match the cart schema."""
        response = client.get("/carts/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), CART_SCHEMA)

    def test_get_cart_has_date(self, client: SyncApiClient) -> None:
        """GET /carts/1 should return a cart with a non-empty date."""
        response = client.get("/carts/1")
        ForgeAssert.status_code(response, 200)
        assert response.json().get("date"), "Cart should have a non-empty date"

    def test_get_carts_1_to_5(self, client: SyncApiClient) -> None:
        """GET /carts/{id} for IDs 1-5 should all return 200 with correct IDs."""
        for cart_id in range(1, 6):
            response = client.get(f"/carts/{cart_id}")
            ForgeAssert.status_code(response, 200)
            assert response.json()["id"] == cart_id


# ---------------------------------------------------------------------------
# GET /carts?startdate=&enddate=
# ---------------------------------------------------------------------------

class TestGetCartsDateRange:
    """Tests for GET /carts with date range filter."""

    def test_date_range_returns_200(self, client: SyncApiClient) -> None:
        """GET /carts?startdate=2020-01-01&enddate=2020-12-31 should return 200."""
        response = client.get("/carts", params={
            "startdate": "2020-01-01",
            "enddate":   "2020-12-31",
        })
        ForgeAssert.status_code(response, 200)

    def test_date_range_returns_list(self, client: SyncApiClient) -> None:
        """Date range filter should always return a list."""
        response = client.get("/carts", params={
            "startdate": "2019-01-01",
            "enddate":   "2023-12-31",
        })
        ForgeAssert.status_code(response, 200)
        assert isinstance(response.json(), list)


# ---------------------------------------------------------------------------
# GET /carts/user/{userId}
# ---------------------------------------------------------------------------

class TestGetCartsByUser:
    """Tests for GET /carts/user/{userId}."""

    def test_get_carts_for_user_1(self, client: SyncApiClient) -> None:
        """GET /carts/user/1 should return 200 with a list of carts."""
        response = client.get("/carts/user/1")
        ForgeAssert.status_code(response, 200)
        assert isinstance(response.json(), list)

    def test_all_carts_belong_to_user(self, client: SyncApiClient) -> None:
        """GET /carts/user/2 — all returned carts must have userId=2."""
        response = client.get("/carts/user/2")
        ForgeAssert.status_code(response, 200)
        for cart in response.json():
            assert cart["userId"] == 2, (
                f"Cart {cart['id']} has userId={cart['userId']}, expected 2"
            )


# ---------------------------------------------------------------------------
# POST /carts
# ---------------------------------------------------------------------------

class TestCreateCart:
    """Tests for POST /carts."""

    def test_create_cart_returns_201(self, client: SyncApiClient) -> None:
        """POST /carts should return 200 or 201 with the new cart."""
        payload = {
            "userId": 5,
            "date": "2024-01-15",
            "products": [
                {"productId": 1, "quantity": 2},
                {"productId": 3, "quantity": 1},
            ],
        }
        response = client.post("/carts", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )

    def test_create_cart_returns_new_id(self, client: SyncApiClient) -> None:
        """POST /carts should return a new cart ID."""
        payload = {
            "userId": 3,
            "date": "2024-06-01",
            "products": [{"productId": 5, "quantity": 3}],
        }
        response = client.post("/carts", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        body = response.json()
        assert "id" in body, "New cart response must contain 'id'"
        assert body["id"] > 0

    def test_create_cart_echoes_user_id(self, client: SyncApiClient) -> None:
        """POST /carts response should contain the submitted userId."""
        payload = {
            "userId": 7,
            "date": "2024-03-10",
            "products": [{"productId": 2, "quantity": 1}],
        }
        response = client.post("/carts", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        ForgeAssert.json_contains(response, {"userId": 7})

    def test_create_cart_with_multiple_products(self, client: SyncApiClient) -> None:
        """POST /carts with multiple products should return 200 or 201."""
        payload = {
            "userId": 1,
            "date": "2024-07-20",
            "products": [
                {"productId": 1,  "quantity": 1},
                {"productId": 5,  "quantity": 2},
                {"productId": 10, "quantity": 3},
                {"productId": 15, "quantity": 1},
            ],
        }
        response = client.post("/carts", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )


# ---------------------------------------------------------------------------
# PUT /carts/{id}
# ---------------------------------------------------------------------------

class TestUpdateCart:
    """Tests for PUT /carts/{id}."""

    def test_update_cart_returns_200(self, client: SyncApiClient) -> None:
        """PUT /carts/1 should return HTTP 200."""
        payload = {
            "userId": 3,
            "date": "2024-12-01",
            "products": [{"productId": 4, "quantity": 5}],
        }
        response = client.put("/carts/1", json=payload)
        ForgeAssert.status_code(response, 200)

    def test_update_cart_reflects_new_user_id(self, client: SyncApiClient) -> None:
        """PUT /carts/1 response should reflect the updated userId."""
        payload = {
            "userId": 9,
            "date": "2024-11-11",
            "products": [{"productId": 7, "quantity": 2}],
        }
        response = client.put("/carts/1", json=payload)
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"userId": 9})


# ---------------------------------------------------------------------------
# DELETE /carts/{id}
# ---------------------------------------------------------------------------

class TestDeleteCart:
    """Tests for DELETE /carts/{id}."""

    def test_delete_cart_returns_200(self, client: SyncApiClient) -> None:
        """DELETE /carts/1 should return HTTP 200."""
        response = client.delete("/carts/1")
        ForgeAssert.status_code(response, 200)

    def test_delete_cart_returns_cart_data(self, client: SyncApiClient) -> None:
        """DELETE /carts/2 should return the deleted cart's data."""
        response = client.delete("/carts/2")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert "id" in body, "Deleted cart data should be returned in response"
