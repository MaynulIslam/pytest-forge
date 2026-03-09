"""
Sample web tests using pytest-forge fixtures.

Demonstrates:
  - `page` fixture (Playwright Page, function-scoped)
  - `WaitUtils.until_element_visible` for explicit waits
  - `DataFactory` for generating realistic test data
  - Automatic screenshot-on-failure (configured in configs/dev.yml)

Run with:
    FORGE_ENV=dev pytest examples/sample_web_test.py -v
"""
from __future__ import annotations

import pytest

# pytest_forge fixtures are imported so pytest can discover them.
# In a real test suite they would be provided via conftest.py.
from pytest_forge.utils.data_factory import DataFactory
from pytest_forge.utils.wait import WaitUtils


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_login_page_loads(page) -> None:  # type: ignore[no-untyped-def]
    """
    Verify that the login page renders the expected elements.

    Uses:
        page    — Playwright Page fixture (function-scoped, auto-closed)
        WaitUtils.until_element_visible — waits for an element before asserting
    """
    # Navigate to the login page
    page.goto("/login")

    # Wait until the email input is visible (up to 30 s by default)
    WaitUtils.until_element_visible(page, "input[name='email']", timeout=10)

    # Assert the page title is correct
    assert "Login" in page.title(), f"Unexpected title: {page.title()}"

    # Assert core form elements are present
    assert page.is_visible("input[name='email']"), "Email field should be visible"
    assert page.is_visible("input[name='password']"), "Password field should be visible"
    assert page.is_visible("button[type='submit']"), "Submit button should be visible"


def test_search_functionality(page) -> None:  # type: ignore[no-untyped-def]
    """
    Verify that the search input returns results.

    Uses:
        page        — Playwright Page fixture
        WaitUtils   — waits for the results list to appear after submission
    """
    page.goto("/")

    # Type a search query
    search_box = "input[placeholder*='Search']"
    WaitUtils.until_element_visible(page, search_box, timeout=10)
    page.fill(search_box, "pytest automation")
    page.press(search_box, "Enter")

    # Wait for the results container to appear
    WaitUtils.until_element_visible(page, ".search-results", timeout=15)

    # Assert at least one result is visible
    results = page.query_selector_all(".search-result-item")
    assert len(results) > 0, "Expected at least one search result"


def test_form_submission(page) -> None:  # type: ignore[no-untyped-def]
    """
    Submit the registration form with generated fake data and verify success.

    Uses:
        page        — Playwright Page fixture (screenshot taken on failure)
        DataFactory — generates a reproducible fake user (seed=42)
        WaitUtils   — waits for the success banner after form submission
    """
    # Generate deterministic fake user data
    factory = DataFactory(seed=42)
    user = factory.user()

    page.goto("/register")

    # Fill in the registration form
    page.fill("input[name='name']", user["name"])
    page.fill("input[name='email']", user["email"])
    page.fill("input[name='password']", user["password"])
    page.fill("input[name='phone']", user["phone"])

    # Submit the form
    page.click("button[type='submit']")

    # Wait for the success message
    WaitUtils.until_element_visible(page, ".success-message", timeout=15)

    success_elem = page.query_selector(".success-message")
    assert success_elem is not None, "Success message element not found"
    assert "success" in (success_elem.inner_text() or "").lower(), (
        "Success message text was unexpected"
    )
