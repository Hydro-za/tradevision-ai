"""
Shared test setup. Sets sane defaults for required env vars BEFORE any
`app.*` module is imported (conftest.py always loads first), so `pytest`
works out of the box. Override DATABASE_URL yourself if your local Postgres
differs from the default.
"""
import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/tradevision"
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-not-for-production")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-fake-key-for-import-only")
os.environ.setdefault("ENVIRONMENT", "development")

import pytest_asyncio  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def _dispose_engine_after_test():
    """
    pytest-asyncio gives each test function its own event loop. SQLAlchemy's
    async engine pools connections across calls, so a connection opened in
    one test's loop is invalid in the next — disposing after every test
    forces a fresh connection per test instead of reusing a stale one.
    """
    yield
    from app.database.session import engine

    await engine.dispose()
