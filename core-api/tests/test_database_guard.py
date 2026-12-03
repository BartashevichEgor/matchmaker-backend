import pytest

from app.core.database_safety import assert_isolated_test_database, assert_local_postgres_server


@pytest.mark.parametrize(
    "database_url",
    [
        "sqlite:////tmp/application.db",
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_api",
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_production",
        "postgresql+psycopg://test:test@db.example.com:5432/matchmaker_test_core",
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_core?host=production-db",
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_core?service=production",
    ],
)
def test_database_guard_rejects_unapproved_database_urls(database_url):
    with pytest.raises(AssertionError, match="isolated PostgreSQL test database"):
        assert_isolated_test_database(database_url)


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_core",
        "postgresql+psycopg://test:test@localhost:5432/matchmaker_test_core",
        "postgresql+psycopg://test:test@127.0.0.1:5432/matchmaker_test_0123456789abcdef0123456789abcdef",
        None,
    ],
)
def test_database_guard_accepts_only_documented_test_databases(database_url):
    assert_isolated_test_database(database_url)


@pytest.mark.parametrize(
    "database_url",
    [
        "postgresql+psycopg://test:test@db.example.com:5432/postgres",
        "postgresql+psycopg://test:test@127.0.0.1:5432/postgres?host=production-db",
        "postgresql+psycopg://test:test@127.0.0.1:5432/postgres?hostaddr=203.0.113.1",
        "postgresql+psycopg://test:test@127.0.0.1:5432/postgres?service=production",
    ],
)
def test_postgres_runner_rejects_nonlocal_server_urls(database_url):
    with pytest.raises(AssertionError, match="local PostgreSQL server"):
        assert_local_postgres_server(database_url)
