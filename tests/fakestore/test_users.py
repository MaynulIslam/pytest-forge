"""
Tests for the Fake Store API — /users endpoints.

Covers:
  - GET    /users          → all users
  - GET    /users/{id}     → single user
  - GET    /users?limit=N  → limited users
  - POST   /users          → create a user  (uses DataFactory)
  - PUT    /users/{id}     → update a user
  - DELETE /users/{id}     → delete a user
"""
from __future__ import annotations

import pytest

from pytest_forge.utils.assertion import ForgeAssert
from pytest_forge.utils.data_factory import DataFactory

from tests.fakestore.conftest import SyncApiClient


# ---------------------------------------------------------------------------
# JSON Schema for a single user
# ---------------------------------------------------------------------------

USER_SCHEMA = {
    "type": "object",
    "required": ["id", "email", "username", "password", "name", "address", "phone"],
    "properties": {
        "id":       {"type": "integer"},
        "email":    {"type": "string"},
        "username": {"type": "string"},
        "password": {"type": "string"},
        "phone":    {"type": "string"},
        "name": {
            "type": "object",
            "required": ["firstname", "lastname"],
            "properties": {
                "firstname": {"type": "string"},
                "lastname":  {"type": "string"},
            },
        },
        "address": {
            "type": "object",
            "required": ["city", "street", "zipcode"],
        },
    },
}

USERS_LIST_SCHEMA = {
    "type": "array",
    "items": USER_SCHEMA,
}


# ---------------------------------------------------------------------------
# GET /users
# ---------------------------------------------------------------------------

class TestGetAllUsers:
    """Tests for GET /users."""

    def test_returns_200(self, client: SyncApiClient) -> None:
        """GET /users should return HTTP 200."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)

    def test_returns_list_of_10_users(self, client: SyncApiClient) -> None:
        """GET /users should return exactly 10 users."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert isinstance(body, list), "Response should be a list"
        assert len(body) == 10, f"Expected 10 users, got {len(body)}"

    def test_each_user_matches_schema(self, client: SyncApiClient) -> None:
        """Every user in GET /users must match the user schema."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), USERS_LIST_SCHEMA)

    def test_response_time_under_3_seconds(self, client: SyncApiClient) -> None:
        """GET /users must respond within 3000 ms."""
        response = client.get("/users")
        ForgeAssert.response_time(response, max_ms=3000)

    def test_all_users_have_email(self, client: SyncApiClient) -> None:
        """Every user must have a non-empty email address."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)
        for user in response.json():
            assert user.get("email"), (
                f"User ID {user.get('id')} is missing an email"
            )

    def test_all_users_have_unique_ids(self, client: SyncApiClient) -> None:
        """All user IDs must be unique."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)
        ids = [u["id"] for u in response.json()]
        assert len(ids) == len(set(ids)), "Duplicate user IDs found!"

    def test_all_users_have_address(self, client: SyncApiClient) -> None:
        """Every user must have an address with city, street, and zipcode."""
        response = client.get("/users")
        ForgeAssert.status_code(response, 200)
        for user in response.json():
            addr = user.get("address", {})
            assert addr.get("city"),    f"User {user['id']} missing address.city"
            assert addr.get("street"),  f"User {user['id']} missing address.street"
            assert addr.get("zipcode"), f"User {user['id']} missing address.zipcode"


# ---------------------------------------------------------------------------
# GET /users?limit=N
# ---------------------------------------------------------------------------

class TestGetUsersWithLimit:
    """Tests for GET /users?limit=N."""

    def test_limit_3_returns_3_users(self, client: SyncApiClient) -> None:
        """GET /users?limit=3 should return exactly 3 users."""
        response = client.get("/users", params={"limit": 3})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 3

    def test_limit_5_returns_5_users(self, client: SyncApiClient) -> None:
        """GET /users?limit=5 should return exactly 5 users."""
        response = client.get("/users", params={"limit": 5})
        ForgeAssert.status_code(response, 200)
        assert len(response.json()) == 5


# ---------------------------------------------------------------------------
# GET /users/{id}
# ---------------------------------------------------------------------------

class TestGetSingleUser:
    """Tests for GET /users/{id}."""

    def test_get_user_1_returns_200(self, client: SyncApiClient) -> None:
        """GET /users/1 should return HTTP 200."""
        response = client.get("/users/1")
        ForgeAssert.status_code(response, 200)

    def test_get_user_1_correct_id(self, client: SyncApiClient) -> None:
        """GET /users/1 should return user with id=1."""
        response = client.get("/users/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"id": 1})

    def test_get_user_matches_schema(self, client: SyncApiClient) -> None:
        """GET /users/1 response must match the user schema."""
        response = client.get("/users/1")
        ForgeAssert.status_code(response, 200)
        ForgeAssert.schema(response.json(), USER_SCHEMA)

    def test_get_user_has_name(self, client: SyncApiClient) -> None:
        """GET /users/1 should return a user with firstname and lastname."""
        response = client.get("/users/1")
        ForgeAssert.status_code(response, 200)
        name = response.json().get("name", {})
        assert name.get("firstname"), "User should have a firstname"
        assert name.get("lastname"),  "User should have a lastname"

    def test_get_users_2_to_5(self, client: SyncApiClient) -> None:
        """GET /users/{id} for IDs 2-5 should all return 200 with correct IDs."""
        for user_id in range(2, 6):
            response = client.get(f"/users/{user_id}")
            ForgeAssert.status_code(response, 200)
            assert response.json()["id"] == user_id


# ---------------------------------------------------------------------------
# POST /users  — uses DataFactory to generate realistic data
# ---------------------------------------------------------------------------

class TestCreateUser:
    """Tests for POST /users using DataFactory-generated data."""

    def test_create_user_returns_201(self, client: SyncApiClient) -> None:
        """POST /users should return 200 or 201 with the new user."""
        factory = DataFactory(seed=42)
        user = factory.user()

        payload = {
            "email":    user["email"],
            "username": user["name"].split()[0].lower(),
            "password": user["password"],
            "name": {
                "firstname": user["name"].split()[0],
                "lastname":  user["name"].split()[-1],
            },
            "address": {
                "city":    user["address"]["city"],
                "street":  user["address"]["street"],
                "number":  1,
                "zipcode": user["address"]["zip"],
                "geolocation": {"lat": "0", "long": "0"},
            },
            "phone": user["phone"],
        }
        response = client.post("/users", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )

    def test_create_user_returns_new_id(self, client: SyncApiClient) -> None:
        """POST /users should return a new user ID."""
        factory = DataFactory(seed=99)
        user = factory.user()

        payload = {
            "email":    user["email"],
            "username": "forge_test_user",
            "password": user["password"],
            "name":     {"firstname": "Forge", "lastname": "Tester"},
            "address":  {"city": "Testville", "street": "123 Test St",
                         "number": 1, "zipcode": "00000",
                         "geolocation": {"lat": "0", "long": "0"}},
            "phone":    "555-0100",
        }
        response = client.post("/users", json=payload)
        assert response.status_code in (200, 201), (
            f"Expected 200 or 201, got {response.status_code}: {response.text}"
        )
        body = response.json()
        assert "id" in body, "New user response must contain 'id'"
        assert body["id"] > 0, f"Expected positive ID, got {body['id']}"

    def test_create_multiple_users_with_factory(self, client: SyncApiClient) -> None:
        """DataFactory can generate 3 unique users, all creatable via POST /users."""
        for seed in [1, 2, 3]:
            factory = DataFactory(seed=seed)
            user = factory.user()
            payload = {
                "email":    user["email"],
                "username": f"forge_user_{seed}",
                "password": user["password"],
                "name":     {"firstname": "Test", "lastname": f"User{seed}"},
                "address":  {"city": "City", "street": "Street",
                             "number": seed, "zipcode": "12345",
                             "geolocation": {"lat": "0", "long": "0"}},
                "phone":    user["phone"],
            }
            response = client.post("/users", json=payload)
            assert response.status_code in (200, 201), (
                f"Seed {seed}: Expected 200 or 201, got {response.status_code}: {response.text}"
            )


# ---------------------------------------------------------------------------
# PUT /users/{id}
# ---------------------------------------------------------------------------

class TestUpdateUser:
    """Tests for PUT /users/{id}."""

    def test_update_user_returns_200(self, client: SyncApiClient) -> None:
        """PUT /users/1 should return HTTP 200."""
        payload = {
            "email":    "updated@forge.test",
            "username": "forge_updated",
            "password": "newpass123",
            "name":     {"firstname": "Updated", "lastname": "User"},
            "address":  {"city": "Updated City", "street": "New St",
                         "number": 99, "zipcode": "99999",
                         "geolocation": {"lat": "0", "long": "0"}},
            "phone":    "000-0000",
        }
        response = client.put("/users/1", json=payload)
        ForgeAssert.status_code(response, 200)

    def test_update_reflects_new_email(self, client: SyncApiClient) -> None:
        """PUT /users/1 response should contain the updated email."""
        payload = {
            "email":    "newemail@forge.io",
            "username": "forge_user",
            "password": "pass",
            "name":     {"firstname": "Forge", "lastname": "Updated"},
            "address":  {"city": "City", "street": "St",
                         "number": 1, "zipcode": "00000",
                         "geolocation": {"lat": "0", "long": "0"}},
            "phone":    "111-1111",
        }
        response = client.put("/users/1", json=payload)
        ForgeAssert.status_code(response, 200)
        ForgeAssert.json_contains(response, {"email": "newemail@forge.io"})


# ---------------------------------------------------------------------------
# DELETE /users/{id}
# ---------------------------------------------------------------------------

class TestDeleteUser:
    """Tests for DELETE /users/{id}."""

    def test_delete_user_returns_200(self, client: SyncApiClient) -> None:
        """DELETE /users/1 should return HTTP 200."""
        response = client.delete("/users/1")
        ForgeAssert.status_code(response, 200)

    def test_delete_returns_user_data(self, client: SyncApiClient) -> None:
        """DELETE /users/2 should return the deleted user's data."""
        response = client.delete("/users/2")
        ForgeAssert.status_code(response, 200)
        body = response.json()
        assert "id" in body, "Deleted user data should be returned in response"
