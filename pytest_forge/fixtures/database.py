"""
Database fixtures for pytest-forge.

Provides session-scoped SQLAlchemy engine and function-scoped session
fixtures with automatic rollback after each test to keep the database clean.
Tests are skipped gracefully when no db_url is configured.
"""
from __future__ import annotations

from typing import Any, Dict, Generator, List, Optional

import pytest

from pytest_forge.core.config import ForgeConfig


# ---------------------------------------------------------------------------
# Engine fixture (session scope)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def db_engine(forge_config: ForgeConfig):  # type: ignore[no-untyped-def]
    """
    Create a SQLAlchemy engine once per test session.

    If ``forge_config.db_url`` is not set, the test(s) that depend on this
    fixture are automatically skipped.

    Args:
        forge_config: Active ForgeConfig injected by pytest.

    Yields:
        A ``sqlalchemy.engine.Engine`` instance.
    """
    if not forge_config.db_url:
        pytest.skip("db_url not configured — skipping database tests")

    from sqlalchemy import create_engine

    engine = create_engine(forge_config.db_url, echo=False)
    yield engine
    engine.dispose()


# ---------------------------------------------------------------------------
# Session fixture (function scope — rolls back after each test)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def db_session(db_engine):  # type: ignore[no-untyped-def]
    """
    Provide a transactional database session that rolls back after each test.

    Uses a savepoint so the entire test body can be undone without touching
    the outer transaction.

    Args:
        db_engine: Session-scoped SQLAlchemy engine.

    Yields:
        A ``sqlalchemy.orm.Session`` bound to the open transaction.
    """
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)  # type: ignore[call-arg]

    yield DatabaseFixture(session)

    session.close()
    transaction.rollback()
    connection.close()


# ---------------------------------------------------------------------------
# DatabaseFixture helper
# ---------------------------------------------------------------------------

class DatabaseFixture:
    """
    Utility class wrapping a SQLAlchemy session with convenience methods.

    Attributes:
        session: The underlying SQLAlchemy ``Session``.
    """

    def __init__(self, session: Any) -> None:
        """
        Initialise the fixture with an active session.

        Args:
            session: A ``sqlalchemy.orm.Session`` instance.
        """
        self.session = session

    def execute_query(self, sql: str) -> List[Any]:
        """
        Execute a raw SQL query and return all results.

        Args:
            sql: Raw SQL string to execute.

        Returns:
            List of row objects (mappings).
        """
        from sqlalchemy import text

        result = self.session.execute(text(sql))
        return list(result.fetchall())

    def insert(self, table: str, data: Dict[str, Any]) -> None:
        """
        Insert a single row into the specified table.

        Args:
            table: Table name (unquoted).
            data:  Column → value mapping for the new row.
        """
        from sqlalchemy import text

        columns = ", ".join(data.keys())
        placeholders = ", ".join(f":{k}" for k in data.keys())
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        self.session.execute(text(sql), data)
        self.session.flush()

    def truncate(self, table: str) -> None:
        """
        Delete all rows from the specified table.

        Args:
            table: Table name (unquoted).
        """
        from sqlalchemy import text

        self.session.execute(text(f"DELETE FROM {table}"))
        self.session.flush()


# ---------------------------------------------------------------------------
# Session-level forge_config (re-declared for standalone fixture files)
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def forge_config() -> ForgeConfig:  # type: ignore[misc]
    """Session-scoped ForgeConfig (re-declared for standalone fixture files)."""
    return ForgeConfig.get_active_config()
