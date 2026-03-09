"""
Tests for the Fake Store API — /products endpoints.

Covers:
  - GET  /products              → all products
  - GET  /products/{id}         → single product
  - GET  /products?limit=N      → limited results
  - GET  /products/categories   → all categories
  - GET  /products/category/{c} → filter by category
  - POST /products              → create a product
  - PUT  /products/{id}         → update a product
  - DELETE /products/{id}       → delete a product
"""
from __future__ import annotations

import pytest

from pytest_forge.utils.assertion import ForgeAssert

from tests.fakestore.conftest import SyncApiClient


# ---------------------------------------------------------------------------
# JSON Schema for a single product
# ---------------------------------------------------------------------------

PRODUCT_SCHEMA = {
    "type": "object",
    "required": ["id", "title", "price", "category", "image", "rating"],
    "properties": {
        "id":          {"type": "integer"},
        "title":       {"type": "string"},
        "price":       {"type": "number"},
        "description": {"type": "string"},
        "category":    {"type": "string"},
        "image":       {"type": "string"},
        "rating": {
            "type": "object",
            "required": ["rate", "count"],
            "properties": {
                "rate":  {"type": "number"},
                "count": {"type": "integer"},
            },
        },
    },
}

PRODUCTS_LIST_SCHEMA = {
    "type": "array",
    "items": PRODUCT_SCHEMA,
}

CATEGORIES = ["electronics", "jewelery", "men's clothing", "women's clothing"]


# ---------------------------------------------------------------------------
# GET /products
# ---------------------------------------------------------------------------

class TestGetAllProducts:
    """Tests for GET /products."""

    def test_returns_200(self, client: SyncApiClient) -> None:
        """GET /products should return HTTP 200."""
        response = client.get("/products")
        ForgeAssert.status_code(response, 200)

    def test_returns_list_of_20_products(self, client: SyncApiClient) -> None:
        """GET /products should return exactly 20 products."""
        response = client.get("/products")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert isinstance(body, list), "Response should be a list"
        assert len(body) == 20, f"Expected 20 products, got {len(body)}"

    def test_each_product_matches_schema(self, client: SyncApiClient) -> None:
        """Every product in GET /products must match the product schema."""
        response = client.get("/products")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), PRODUCTS_LIST_SCHEMA)

    def test_response_time_under_3_seconds(self, client: SyncApiClient) -> None:
        """GET /products must respond within 3000 ms."""
        response = client.get("/products")
        ForgeAssert.response_time(response, max_ms=3000)

    def test_products_have_positive_prices(self, client: SyncApiClient) -> None:
        """All products must have a price greater than 0."""
        response = client.get("/products")
        ForgeAssert.status_code(response, 200)
        for product in response.json():
            assert product["price"] > 0, (
                f"Product '{product['title']}' has invalid price: {product['price']}"
            )

    def test_products_have_valid_categories(self, client: SyncApiClient) -> None:
        """All products must belong to one of the 4 known categories."""
        response = client.get("/products")
        ForgeAssert.status_code(response, 200)
        for product in response.json():
            assert product["category"] in CATEGORIES, (
                f"Unknown category: '{product['category']}'"
            )


# ---------------------------------------------------------------------------
# GET /products?limit=N
# ---------------------------------------------------------------------------

class TestGetProductsWithLimit:
    """Tests for GET /products?limit=N query parameter."""

    def test_limit_5_returns_5_products(self, client: SyncApiClient) -> None:
        """GET /products?limit=5 should return exactly 5 products."""
        response = client.get("/products", params={"limit": 5})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 5, f"Expected 5 products, got {len(response.json())}"

    def test_limit_1_returns_1_product(self, client: SyncApiClient) -> None:
        """GET /products?limit=1 should return exactly 1 product."""
        response = client.get("/products", params={"limit": 1})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 1

    def test_limit_10_returns_10_products(self, client: SyncApiClient) -> None:
        """GET /products?limit=10 should return exactly 10 products."""
        response = client.get("/products", params={"limit": 10})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 10


# ---------------------------------------------------------------------------
# GET /products/{id}
# ---------------------------------------------------------------------------

class TestGetSingleProduct:
    """Tests for GET /products/{id}."""

    def test_get_product_1_returns_200(self, client: SyncApiClient) -> None:
        """GET /products/1 should return HTTP 200."""
        response = client.get("/products/1")
        ForgeAssert.status_code(response, 200)

    def test_get_product_1_correct_id(self, client: SyncApiClient) -> None:
        """GET /products/1 should return product with id=1."""
        response = client.get("/products/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"id": 1})

    def test_get_product_1_matches_schema(self, client: SyncApiClient) -> None:
        """GET /products/1 response must match the product schema."""
        response = client.get("/products/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), PRODUCT_SCHEMA)

    def test_get_product_has_title(self, client: SyncApiClient) -> None:
        """GET /products/1 should have a non-empty title."""
        response = client.get("/products/1")
        body = response.json()
        assert body["title"], "Product title should not be empty"

    def test_get_multiple_products_by_id(self, client: SyncApiClient) -> None:
        """GET /products/{id} for IDs 1-5 should all return 200."""
        for product_id in range(1, 6):
            response = client.get(f"/products/{product_id}")
            ForgeAssert.status_code(response, 200)
            assert response.json()["id"] == product_id


# ---------------------------------------------------------------------------
# GET /products/categories
# ---------------------------------------------------------------------------

class TestGetCategories:
    """Tests for GET /products/categories."""

    def test_returns_200(self, client: SyncApiClient) -> None:
        """GET /products/categories should return HTTP 200."""
        response = client.get("/products/categories")
        ForgeAssert.status_code(response, 200)

    def test_returns_4_categories(self, client: SyncApiClient) -> None:
        """GET /products/categories should return exactly 4 categories."""
        response = client.get("/products/categories")
        ForgeAssert.status_code(response, 200)
        categories = response.json()
        assert len(categories) == 4, f"Expected 4 categories, got {len(categories)}"

    def test_contains_expected_categories(self, client: SyncApiClient) -> None:
        """All 4 known categories must be present."""
        response = client.get("/products/categories")
        ForgeAssert.status_code(response, 200)
        returned = response.json()
        for category in CATEGORIES:
            assert category in returned, f"Missing category: '{category}'"

    def test_categories_are_strings(self, client: SyncApiClient) -> None:
        """Every category must be a string."""
        response = client.get("/products/categories")
        for cat in response.json():
            assert isinstance(cat, str), f"Category is not a string: {cat}"


# ---------------------------------------------------------------------------
# GET /products/category/{category}
# ---------------------------------------------------------------------------

class TestGetProductsByCategory:
    """Tests for GET /products/category/{category}."""

    def test_electronics_returns_products(self, client: SyncApiClient) -> None:
        """GET /products/category/electronics should return products."""
        response = client.get("/products/category/electronics")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert len(body) > 0, "Expected at least one electronics product"

    def test_all_products_in_category_match(self, client: SyncApiClient) -> None:
        """All products returned for 'jewelery' must have category='jewelery'."""
        response = client.get("/products/category/jewelery")
        ForgeAssert.status_code(response, 200)
        for product in response.json():
            assert product["category"] == "jewelery", (
                f"Product '{product['title']}' has wrong category: {product['category']}"
            )

    def test_mens_clothing_category(self, client: SyncApiClient) -> None:
        """GET /products/category/men's clothing should return 200."""
        response = client.get("/products/category/men's clothing")
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) > 0

    def test_womens_clothing_category(self, client: SyncApiClient) -> None:
        """GET /products/category/women's clothing should return 200."""
        response = client.get("/products/category/women's clothing")
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) > 0


# ---------------------------------------------------------------------------
# POST /products
# ---------------------------------------------------------------------------

class TestCreateProduct:
    """Tests for POST /products."""

    def test_create_product_returns_201(self, client: SyncApiClient) -> None:
        """POST /products should return 200 or 201 with the new product."""
        payload = {
            "title": "pytest-forge Test Product",
            "price": 29.99,
            "description": "A product created by pytest-forge tests",
            "image": "https://fakestoreapi.com/img/test.png",
            "category": "electronics",
        }
        response = client.post("/products", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )

    def test_create_product_echoes_title(self, client: SyncApiClient) -> None:
        """POST /products response should contain the submitted title."""
        payload = {
            "title": "Unique Test Gadget",
            "price": 49.99,
            "description": "Test description",
            "image": "https://fakestoreapi.com/img/test.png",
            "category": "electronics",
        }
        response = client.post("/products", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        ForgeAssert.json_contains(response, {"title": "Unique Test Gadget"})

    def test_create_product_returns_new_id(self, client: SyncApiClient) -> None:
        """POST /products should return a new product ID."""
        payload = {
            "title": "New Product",
            "price": 9.99,
            "description": "Test",
            "image": "https://fakestoreapi.com/img/test.png",
            "category": "jewelery",
        }
        response = client.post("/products", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        body = response.json()
        assert "id" in body, "Response should contain an 'id' field"
        assert body["id"] > 0, f"Expected positive ID, got {body['id']}"


# ---------------------------------------------------------------------------
# PUT /products/{id}
# ---------------------------------------------------------------------------

class TestUpdateProduct:
    """Tests for PUT /products/{id}."""

    def test_update_product_returns_200(self, client: SyncApiClient) -> None:
        """PUT /products/1 should return HTTP 200."""
        payload = {
            "title": "Updated Backpack",
            "price": 89.99,
            "description": "Updated by pytest-forge",
            "image": "https://fakestoreapi.com/img/test.png",
            "category": "men's clothing",
        }
        response = client.put("/products/1", json=payload)
        ForgeAssert.status_code(response, 200)

    def test_update_reflects_new_title(self, client: SyncApiClient) -> None:
        """PUT /products/2 response should reflect the updated title."""
        payload = {
            "title": "forge-updated title",
            "price": 15.00,
            "description": "Updated",
            "image": "https://fakestoreapi.com/img/test.png",
            "category": "jewelery",
        }
        response = client.put("/products/2", json=payload)
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"title": "forge-updated title"})


# ---------------------------------------------------------------------------
# DELETE /products/{id}
# ---------------------------------------------------------------------------

class TestDeleteProduct:
    """Tests for DELETE /products/{id}."""

    def test_delete_product_returns_200(self, client: SyncApiClient) -> None:
        """DELETE /products/1 should return HTTP 200."""
        response = client.delete("/products/1")
        ForgeAssert.status_code(response, 200)

    def test_delete_returns_deleted_product(self, client: SyncApiClient) -> None:
        """DELETE /products/2 should return the deleted product data."""
        response = client.delete("/products/2")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert "id" in body, "Deleted product should be returned in response"
