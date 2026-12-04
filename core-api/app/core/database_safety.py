import ipaddress
import re

from sqlalchemy.engine import URL, make_url


def assert_local_postgres_server(database_url: str | URL) -> URL:
    try:
        url = make_url(database_url) if isinstance(database_url, str) else database_url
    except Exception:
        raise AssertionError("Test database URL must point to a local PostgreSQL server") from None
    host = url.host or ""
    try:
        is_loopback_host = ipaddress.ip_address(host).is_loopback
    except ValueError:
        is_loopback_host = host.lower() == "localhost"
    has_host_override = any(key in url.query for key in ("host", "hostaddr", "service"))
    if url.get_backend_name() != "postgresql" or not is_loopback_host or has_host_override:
        raise AssertionError("Test database URL must point to a local PostgreSQL server")
    return url


def assert_isolated_test_database(database_url: str | None) -> None:
    if database_url is None:
        return
    try:
        url = assert_local_postgres_server(database_url)
    except Exception:
        raise AssertionError(
            "MATCHMAKER_TEST_DATABASE_URL must point to an isolated PostgreSQL test database"
        ) from None
    database_name = url.database or ""
    is_core_database = database_name == "matchmaker_test_core"
    is_generated_database = re.fullmatch(r"matchmaker_test_[0-9a-f]{32}", database_name) is not None
    if not (is_core_database or is_generated_database):
        raise AssertionError(
            "MATCHMAKER_TEST_DATABASE_URL must point to an isolated PostgreSQL test database"
        )
