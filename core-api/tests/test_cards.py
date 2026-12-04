import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.api.profiles import edit_profile
from app.models import Skill, User
from app.schemas import ProfileUpdate
from tests.test_matching import make_project


def publish_profile(client, headers, first_name):
    assert (
        client.patch(
            "/api/v1/profiles/me",
            headers=headers,
            json={
                "first_name": first_name,
                "bio": "Builds software for teams.",
                "role_id": 1,
                "visibility": "published",
                "work_format": "remote",
            },
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 5}]}
        ).status_code
        == 200
    )


def test_profile_patch_saves_fields_and_skills_together(client, account):
    _, headers, _ = account("profile-combined-patch@example.com")

    result = client.patch(
        "/api/v1/profiles/me",
        headers=headers,
        json={
            "first_name": "Ada",
            "bio": "Builds accessible software.",
            "skills": [{"skill_id": 1, "level": 5}, {"skill_id": 2, "level": 3}],
        },
    )

    assert result.status_code == 200, result.text
    assert result.json()["first_name"] == "Ada"
    assert result.json()["bio"] == "Builds accessible software."
    assert result.json()["skills"] == [{"skill_id": 1, "level": 5}, {"skill_id": 2, "level": 3}]


def test_profile_patch_with_unknown_skill_changes_neither_fields_nor_skills(client, account):
    _, headers, _ = account("profile-invalid-combined-patch@example.com")
    initial = client.patch(
        "/api/v1/profiles/me", headers=headers, json={"first_name": "Before", "bio": "Before bio."}
    )
    assert initial.status_code == 200
    initial_skills = client.put(
        "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 2}]}
    )
    assert initial_skills.status_code == 200

    invalid = client.patch(
        "/api/v1/profiles/me",
        headers=headers,
        json={"first_name": "After", "bio": "After bio.", "skills": [{"skill_id": 999, "level": 5}]},
    )
    current = client.get("/api/v1/profiles/me", headers=headers)

    assert invalid.status_code == 422
    assert current.status_code == 200
    assert current.json()["first_name"] == "Before"
    assert current.json()["bio"] == "Before bio."
    assert current.json()["skills"] == [{"skill_id": 1, "level": 2}]


def test_profile_patch_without_skills_preserves_existing_skills(client, account):
    _, headers, _ = account("profile-omitted-skills-patch@example.com")
    initial = client.put(
        "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 4}]}
    )
    assert initial.status_code == 200

    updated = client.patch("/api/v1/profiles/me", headers=headers, json={"first_name": "Grace"})

    assert updated.status_code == 200, updated.text
    assert updated.json()["first_name"] == "Grace"
    assert updated.json()["skills"] == [{"skill_id": 1, "level": 4}]


def test_profile_patch_with_empty_skills_clears_existing_skills(client, account):
    _, headers, _ = account("profile-clear-skills-patch@example.com")
    initial = client.put(
        "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 4}]}
    )
    assert initial.status_code == 200

    updated = client.patch("/api/v1/profiles/me", headers=headers, json={"skills": []})

    assert updated.status_code == 200, updated.text
    assert updated.json()["skills"] == []


def test_profile_patch_rolls_back_fields_and_skills_when_commit_fails(client, account, db, monkeypatch):
    user, headers, _ = account("profile-patch-commit-failure@example.com")
    initial = client.patch("/api/v1/profiles/me", headers=headers, json={"first_name": "Before"})
    initial_skills = client.put(
        "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 2}]}
    )
    assert initial.status_code == initial_skills.status_code == 200

    rollback = db.rollback
    rollback_calls = []

    def fail_commit():
        raise SQLAlchemyError("simulated database failure")

    def record_rollback():
        rollback_calls.append(True)
        rollback()

    monkeypatch.setattr(db, "commit", fail_commit)
    monkeypatch.setattr(db, "rollback", record_rollback)
    with pytest.raises(SQLAlchemyError):
        edit_profile(
            ProfileUpdate(first_name="After", skills=[{"skill_id": 2, "level": 5}]),
            db.get(User, user["id"]),
            db,
        )

    current = client.get("/api/v1/profiles/me", headers=headers)
    assert rollback_calls == [True]
    assert current.status_code == 200
    assert current.json()["first_name"] == "Before"
    assert current.json()["skills"] == [{"skill_id": 1, "level": 2}]


@pytest.mark.parametrize(
    "skills",
    [
        [{"skill_id": 1, "level": 2}, {"skill_id": 1, "level": 4}],
        [{"skill_id": skill_id, "level": 3} for skill_id in range(1, 102)],
    ],
)
def test_profile_patch_rejects_duplicate_or_over_limit_skills(client, account, skills):
    _, headers, _ = account(f"profile-invalid-skills-{len(skills)}-{skills[0]['skill_id']}@example.com")

    assert client.patch("/api/v1/profiles/me", headers=headers, json={"skills": skills}).status_code == 422


def test_catalogs_filter_paginate_and_hide_unpublished_cards(client, account):
    viewer, headers, _ = account("catalog-viewer@example.com")
    profile_user, profile_headers, _ = account("published-profile@example.com")
    hidden_user, hidden_headers, _ = account("hidden-profile@example.com")
    publish_profile(client, profile_headers, "Public")
    assert (
        client.patch("/api/v1/profiles/me", headers=hidden_headers, json={"visibility": "hidden"}).status_code
        == 200
    )

    visible_profiles = client.get("/api/v1/profiles?skill_id=1&role_id=1", headers=headers)
    assert visible_profiles.status_code == 200
    assert [profile["user_id"] for profile in visible_profiles.json()] == [profile_user["id"]]
    searched_profiles = client.get("/api/v1/profiles?q=published-profile&work_format=remote", headers=headers)
    assert [profile["user_id"] for profile in searched_profiles.json()] == [profile_user["id"]]
    assert client.get("/api/v1/profiles?work_format=hybrid", headers=headers).json() == []
    assert client.get(f"/api/v1/profiles/{hidden_user['id']}", headers=headers).status_code == 404
    assert "birth_date" not in visible_profiles.json()[0]
    assert "email" not in visible_profiles.json()[0]

    _, first_owner, _ = account("first-project@example.com")
    _, second_owner, _ = account("second-project@example.com")
    _, draft_owner, _ = account("draft-project@example.com")
    first = make_project(
        client,
        first_owner,
        kind="company",
        title="Alpha Hiring",
        work_format="hybrid",
        role_ids=[1],
    )
    second = make_project(
        client, second_owner, skill=5, kind="project", title="Beta Studio", work_format="remote", role_ids=[2]
    )
    draft = make_project(client, draft_owner, visibility="draft", title="Private Draft")

    all_public = client.get("/api/v1/projects?limit=1", headers=headers).json()
    assert len(all_public) == 1 and all_public[0]["id"] == second["id"]
    filtered = client.get("/api/v1/projects?kind=company&work_format=hybrid", headers=headers).json()
    assert [item["id"] for item in filtered] == [first["id"]]
    assert [item["id"] for item in client.get("/api/v1/projects?q=Alpha", headers=headers).json()] == [
        first["id"]
    ]
    assert [item["id"] for item in client.get("/api/v1/projects?skill_id=5", headers=headers).json()] == [
        second["id"]
    ]
    assert [item["id"] for item in client.get("/api/v1/projects?role_id=2", headers=headers).json()] == [
        second["id"]
    ]
    assert all(item["id"] != draft["id"] for item in client.get("/api/v1/projects", headers=headers).json())
    assert client.get("/api/v1/projects/mine", headers=draft_owner).json()["id"] == draft["id"]
    assert [item["id"] for item in client.get("/api/v1/projects?mine=true", headers=draft_owner).json()] == [
        draft["id"]
    ]
    assert client.get("/api/v1/projects?offset=1&limit=1", headers=headers).json()[0]["id"] == first["id"]
    assert viewer["id"] not in {profile_user["id"], hidden_user["id"]}


def test_project_urls_can_be_updated_and_are_bounded(client, account):
    _, headers, _ = account("project-url-owner@example.com")
    project = make_project(client, headers)
    payload = {
        "title": project["title"],
        "description": project["description"],
        "skills": project["skills"],
        "role_ids": project["role_ids"],
        "visibility": "published",
        "website_url": "https://example.com/project",
        "logo_url": "https://example.com/logo.png",
    }
    updated = client.put(f"/api/v1/projects/{project['id']}", headers=headers, json=payload)
    assert updated.status_code == 200, updated.text
    assert updated.json()["website_url"] == "https://example.com/project"
    assert updated.json()["logo_url"] == "https://example.com/logo.png"

    prefix = "https://example.com/"
    oversized = prefix + "a" * (301 - len(prefix))
    _, other_headers, _ = account("other-url-owner@example.com")
    for field in ("website_url", "logo_url"):
        invalid = {**payload, field: oversized}
        assert client.post("/api/v1/projects", headers=other_headers, json=invalid).status_code == 422


def test_create_skill_reuses_casefolded_existing_item(client, account, db):
    _, headers, _ = account("skill-casefold@example.com")
    canonical = client.post("/api/v1/skills", headers=headers, json={"name": "Straße"})
    reused = client.post("/api/v1/skills", headers=headers, json={"name": "  STRASSE  "})

    assert canonical.status_code == reused.status_code == 200
    assert reused.json() == canonical.json()
    assert db.scalar(select(func.count()).select_from(Skill).where(Skill.normalized_name == "strasse")) == 1


def test_skill_search_uses_casefolded_name(client, account):
    _, headers, _ = account("skill-search-casefold@example.com")
    created = client.post("/api/v1/skills", headers=headers, json={"name": "Straße"}).json()

    result = client.get("/api/v1/skills?q=%20STRASSE%20", headers=headers)

    assert [skill["id"] for skill in result.json()] == [created["id"]]
    assert result.json()[0]["name"] == "Straße"


@pytest.mark.parametrize("name", ["", "   ", "x" * 81])
def test_create_skill_rejects_blank_and_overlong_names(client, account, db, name):
    _, headers, _ = account(f"skill-invalid-{len(name)}@example.com")

    response = client.post("/api/v1/skills", headers=headers, json={"name": name})

    assert response.status_code == 422
    assert db.scalar(select(func.count()).select_from(Skill)) == 10


def test_create_skill_requires_verified_user(client, account, db):
    anonymous = client.post("/api/v1/skills", json={"name": "Custom skill"})
    assert anonymous.status_code == 401

    user, headers, _ = account("unverified-skill@example.com")
    record = db.get(User, user["id"])
    record.is_verified = False
    db.commit()

    assert client.post("/api/v1/skills", headers=headers, json={"name": "Custom skill"}).status_code == 403


def test_create_skill_is_rate_limited_per_user(client, account):
    _, headers, _ = account("skill-user-limit@example.com")
    for index in range(20):
        response = client.post("/api/v1/skills", headers=headers, json={"name": f"User Skill {index}"})
        assert response.status_code == 200, response.text

    limited = client.post("/api/v1/skills", headers=headers, json={"name": "User Skill Overflow"})

    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "3600"


def test_create_skill_is_rate_limited_per_ip(client, account):
    for user_index in range(3):
        _, headers, _ = account(f"skill-ip-limit-{user_index}@example.com")
        for skill_index in range(20):
            response = client.post(
                "/api/v1/skills",
                headers=headers,
                json={"name": f"IP User {user_index} Skill {skill_index}"},
            )
            assert response.status_code == 200, response.text

    _, headers, _ = account("skill-ip-limit-overflow@example.com")
    limited = client.post("/api/v1/skills", headers=headers, json={"name": "IP Skill Overflow"})

    assert limited.status_code == 429
    assert limited.headers["Retry-After"] == "3600"
