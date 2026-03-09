"""
Global pytest configuration and shared fixtures for the pytest-forge test suite.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

import pytest

from pytest_forge.core.config import ForgeConfig


# ---------------------------------------------------------------------------
# Markers
# ---------------------------------------------------------------------------

def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers to suppress PytestUnknownMarkWarning."""
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: marks integration tests")
    config.addinivalue_line("markers", "flaky: marks known-flaky tests")


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def forge_config() -> ForgeConfig:
    """
    Session-scoped ForgeConfig loaded from configs/dev.yml.

    Falls back to programmatic defaults if the YAML is not found.

    Returns:
        Active ForgeConfig for the test session.
    """
    dev_yml = Path(__file__).parent.parent / "configs" / "dev.yml"
    if dev_yml.exists():
        return ForgeConfig.load_from_yaml(str(dev_yml))
    return ForgeConfig(environment="dev", parallel_workers=2)


@pytest.fixture
def tmp_report_dir(tmp_path: Path) -> Path:
    """
    Provide a temporary directory for report output during tests.

    Args:
        tmp_path: pytest-supplied temporary directory (function scope).

    Returns:
        Path object pointing to a ``reports/`` sub-directory.
    """
    report_dir = tmp_path / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    return report_dir
