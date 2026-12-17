import pytest
from sqlalchemy import func, select

from app.models import Role, User


def test_create_role_reuses_casefolded_name_and_searches_it(client, account, db):
    _, headers, _ = account("custom-role@example.com")

    created = client.post("/api/v1/roles", headers=headers, json={"name": "  QA Engineer  "})
    reused = client.post("/api/v1/roles", headers=headers, json={"name": "qa engineer"})
    searched = client.get("/api/v1/roles?q=%20QA%20", headers=headers)

    assert created.status_code == reused.status_code == 200
    assert reused.json() == created.json()
    assert created.json() in searched.json()
    assert db.scalar(select(func.count()).select_from(Role).where(Role.normalized_name == "qa engineer")) == 1


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_create_role_rejects_blank_and_overlong_names(client, account, db, name):
    _, headers, _ = account(f"invalid-role-{len(name)}@example.com")
    existing = db.scalar(select(func.count()).select_from(Role))

    response = client.post("/api/v1/roles", headers=headers, json={"name": name})

    assert response.status_code == 422
    assert db.scalar(select(func.count()).select_from(Role)) == existing


def test_create_role_requires_verified_user(client, account, db):
    assert client.post("/api/v1/roles", json={"name": "Custom Role"}).status_code == 401

    user, headers, _ = account("unverified-role@example.com")
    record = db.get(User, user["id"])
    record.is_verified = False
    db.commit()

    assert client.post("/api/v1/roles", headers=headers, json={"name": "Custom Role"}).status_code == 403


def test_create_role_is_rate_limited_per_user(client, account):
    _, headers, _ = account("role-user-limit@example.com")
    for index in range(20):
        response = client.post("/api/v1/roles", headers=headers, json={"name": f"Custom Role {index}"})
        assert response.status_code == 200, response.text

    limited = client.post("/api/v1/roles", headers=headers, json={"name": "Custom Role Overflow"})

    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "3600"
