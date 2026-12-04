from types import SimpleNamespace

import pytest
from sqlalchemy import event, func, select

from app.cli import seed
from app.db import engine
from app.models import Match, Notification, Project, ProjectMember, User
from app.services.scoring import cosine


@pytest.mark.parametrize(
    "left,right,expected",
    [
        ({}, {}, 0),
        ({1: 5}, {}, 0),
        ({1: 5}, {2: 5}, 0),
        ({1: 1}, {1: 5}, 1),
        ({1: 3, 2: 4}, {1: 3, 2: 4}, 1),
        ({1: 1, 2: 1}, {1: 1}, 2**-0.5),
    ],
)
def test_cosine(left, right, expected):
    assert cosine(left, right) == pytest.approx(expected)


def make_project(client, headers, skill=1, **overrides):
    payload = {
        "title": "Hackathon team",
        "description": "We are building a project together.",
        "skills": [{"skill_id": skill, "weight": 5}],
        "role_ids": [1],
        "visibility": "published",
    }
    payload.update(overrides)
    result = client.post(
        "/api/v1/projects",
        headers=headers,
        json=payload,
    )
    assert result.status_code == 201, result.text
    return result.json()


def make_mutual_match(client, owner_headers, candidate, candidate_headers, project):
    response = client.patch(
        "/api/v1/profiles/me", headers=candidate_headers, json={"visibility": "published"}
    )
    assert response.status_code == 200, response.text
    first = client.put(
        f"/api/v1/projects/{project['id']}/my-swipe", headers=candidate_headers, json={"decision": "like"}
    )
    assert first.status_code == 200 and first.json()["match"] is None
    second = client.put(
        f"/api/v1/projects/{project['id']}/candidates/{candidate['id']}/swipe",
        headers=owner_headers,
        json={"decision": "like"},
    )
    assert second.status_code == 200 and second.json()["match"]
    return second.json()["match"]


def publish_profile(client, headers, *, skill=1, work_format="remote"):
    updated = client.patch(
        "/api/v1/profiles/me",
        headers=headers,
        json={
            "first_name": "Test",
            "last_name": "Candidate",
            "bio": "Looking for a collaborative project.",
            "role_id": 1,
            "visibility": "published",
            "work_format": work_format,
        },
    )
    assert updated.status_code == 200, updated.text
    result = client.put(
        "/api/v1/profiles/me/skills",
        headers=headers,
        json={"skills": [{"skill_id": skill, "level": 4}]},
    )
    assert result.status_code == 200, result.text


def get_with_select_count(client, path, headers):
    count = 0

    def count_selects(_connection, _cursor, statement, _parameters, _context, _executemany):
        nonlocal count
        if statement.lstrip().lower().startswith("select"):
            count += 1

    event.listen(engine, "before_cursor_execute", count_selects)
    try:
        response = client.get(path, headers=headers)
    finally:
        event.remove(engine, "before_cursor_execute", count_selects)
    assert response.status_code == 200, response.text
    return response.json(), count


def test_second_project_is_rejected(client, account):
    _, headers, _ = account("single-owner@example.com")
    make_project(client, headers)
    result = client.post(
        "/api/v1/projects",
        headers=headers,
        json={"title": "Second project", "description": "A second project description."},
    )
    assert result.status_code == 409


def test_demo_seed_is_idempotent_and_respects_one_project_per_owner(db, monkeypatch):
    monkeypatch.setattr("app.core.config.get_settings", lambda: SimpleNamespace(environment="local"))
    seed()
    seed()

    owner = db.scalar(select(User).where(User.email == "demo@matchmaker.local"))
    assert owner is not None
    assert db.scalar(select(func.count()).select_from(Project).where(Project.owner_id == owner.id)) == 1


def test_profile_validation_and_privacy(client, account):
    owner, headers, _ = account()
    _, other, _ = account("other@example.com")
    assert (
        client.patch(
            "/api/v1/profiles/me",
            headers=headers,
            json={
                "github_url": "https://github.com/" + "a" * 300,
            },
        ).status_code
        == 422
    )
    assert (
        client.patch("/api/v1/profiles/me", headers=headers, json={"birth_date": "2999-01-01"}).status_code
        == 422
    )
    assert client.patch("/api/v1/profiles/me", headers=headers, json={"role_id": 9999}).status_code == 422
    result = client.patch(
        "/api/v1/profiles/me",
        headers=headers,
        json={"first_name": "Егор", "birth_date": "2005-01-01", "visibility": "published"},
    )
    assert result.status_code == 200
    assert result.json()["first_name"] == "Егор"
    result = client.get(f"/api/v1/profiles/{owner['id']}", headers=other)
    assert result.status_code == 200
    assert "birth_date" not in result.json() and "email" not in result.json()
    assert (
        client.put(
            "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 6}]}
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 999, "level": 1}]}
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 1}] * 2}
        ).status_code
        == 422
    )


def test_recommendations_and_match_permissions(client, account, db, monkeypatch):
    owner, owner_headers, _ = account("owner@example.com")
    candidate, headers, _ = account("candidate@example.com")
    _, outsider, _ = account("outsider@example.com")
    project = make_project(client, owner_headers)
    _, other_owner_headers, _ = account("other-owner@example.com")
    unrelated = make_project(client, other_owner_headers, skill=5)
    assert (
        client.patch("/api/v1/profiles/me", headers=headers, json={"visibility": "published"}).status_code
        == 200
    )
    assert (
        client.put(
            "/api/v1/profiles/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 5}]}
        ).status_code
        == 200
    )
    ranked = client.get("/api/v1/recommendations/projects", headers=headers).json()
    assert ranked[0]["project"]["id"] == project["id"] and ranked[0]["score"] == 1
    assert ranked[1]["project"]["id"] == unrelated["id"] and ranked[1]["score"] == 0
    assert (
        client.get(
            f"/api/v1/projects/{project['id']}/recommendations/candidates", headers=outsider
        ).status_code
        == 403
    )
    candidates = client.get(
        f"/api/v1/projects/{project['id']}/recommendations/candidates", headers=owner_headers
    ).json()
    assert candidates[0]["profile"]["user_id"] == candidate["id"]
    first = client.put(
        f"/api/v1/projects/{project['id']}/my-swipe", headers=headers, json={"decision": "like"}
    )
    assert first.status_code == 200 and first.json()["match"] is None
    path = f"/api/v1/projects/{project['id']}/candidates/{candidate['id']}/swipe"
    assert client.put(path, headers=outsider, json={"decision": "like"}).status_code == 403
    result = client.put(path, headers=owner_headers, json={"decision": "like"})
    assert result.status_code == 200, result.text
    match = result.json()["match"]
    assert match and match["room_key"] == f"match:{match['id']}"
    assert match["project"] == {
        "id": project["id"],
        "title": project["title"],
        "owner_id": owner["id"],
        "kind": "project",
    }
    assert match["candidate"]["user_id"] == candidate["id"]
    assert match["candidate"]["display_name"] == candidate["username"]
    assert match["candidate"]["headline"] is None
    assert match["candidate"]["avatar_url"] is None
    assert "email" not in match["candidate"] and "birth_date" not in match["candidate"]
    assert (
        client.put(path, headers=owner_headers, json={"decision": "like"}).json()["match"]["id"]
        == match["id"]
    )
    assert client.put(path, headers=owner_headers, json={"decision": "pass"}).status_code == 409
    assert db.scalar(select(func.count()).select_from(Match)) == 1
    assert (
        db.scalar(select(func.count()).select_from(Notification).where(Notification.type == "match_created"))
        == 2
    )
    assert client.get(f"/api/v1/matches/{match['id']}/chat-access", headers=outsider).status_code == 403
    detail = client.get(f"/api/v1/matches/{match['id']}", headers=headers)
    assert detail.status_code == 200
    detail_data = detail.json()
    assert detail_data.pop("created_at")
    assert detail_data == {key: value for key, value in match.items() if key != "created_at"}
    assert client.get(f"/api/v1/matches/{match['id']}", headers=owner_headers).status_code == 200
    assert client.get(f"/api/v1/matches/{match['id']}", headers=outsider).status_code == 403
    assert client.get("/api/v1/matches/99999", headers=headers).status_code == 404
    access = client.get(f"/api/v1/matches/{match['id']}/chat-access", headers=headers)
    assert access.status_code == 200
    access_data = access.json()
    assert access_data["current_user_id"] == candidate["id"]
    assert access_data.pop("created_at")
    expected_access = match | {
        "allowed": True,
        "current_user_id": candidate["id"],
        "project_owner_id": owner["id"],
        "expires_at": None,
    }
    expected_access.pop("created_at")
    assert access_data == expected_access
    send_access = client.post(f"/api/v1/matches/{match['id']}/chat-send-access", headers=headers)
    assert send_access.status_code == 200
    assert send_access.json()["current_user_id"] == candidate["id"]
    assert client.post(f"/api/v1/matches/{match['id']}/chat-send-access", headers=outsider).status_code == 403

    def block_chat_send(*_args, **_kwargs):
        from fastapi import HTTPException

        raise HTTPException(429, "Too many requests. Try later.", headers={"Retry-After": "60"})

    monkeypatch.setattr("app.api.swipes.limit", block_chat_send)
    limited = client.post(f"/api/v1/matches/{match['id']}/chat-send-access", headers=headers)
    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "60"
    assert client.get("/api/v1/matches", headers=outsider).json() == []
    assert client.post(f"/api/v1/matches/{match['id']}/join", headers=headers).status_code == 200
    assert client.post(f"/api/v1/matches/{match['id']}/join", headers=headers).status_code == 200
    assert db.scalar(select(func.count()).select_from(ProjectMember)) == 1
    assert all(
        p["project"]["id"] != project["id"]
        for p in client.get("/api/v1/recommendations/projects", headers=headers).json()
    )


def test_project_recommendation_order_and_pagination_are_stable_for_equal_scores(client, account):
    _, candidate_headers, _ = account("project-page-candidate@example.com")
    publish_profile(client, candidate_headers)
    expected_ids = []
    for index in range(3):
        _, owner_headers, _ = account(f"project-page-owner-{index}@example.com")
        project = make_project(client, owner_headers, title=f"Equal score {index}")
        expected_ids.append(project["id"])

    first = client.get("/api/v1/recommendations/projects?offset=0&limit=2", headers=candidate_headers)
    second = client.get("/api/v1/recommendations/projects?offset=2&limit=2", headers=candidate_headers)

    assert first.status_code == second.status_code == 200
    assert [item["project"]["id"] for item in first.json()] == expected_ids[:2]
    assert [item["project"]["id"] for item in second.json()] == expected_ids[2:]
    assert [item["score"] for item in first.json() + second.json()] == [1, 1, 1]


def test_candidate_recommendation_order_and_pagination_keep_empty_vector_ties(client, account):
    _, owner_headers, _ = account("candidate-page-owner@example.com", mode="project")
    project = make_project(client, owner_headers)
    expected_ids = []
    for index in range(3):
        candidate, candidate_headers, _ = account(f"candidate-page-{index}@example.com")
        publish_profile(client, candidate_headers, skill=5 if index else 1)
        if index == 0:
            assert (
                client.put(
                    "/api/v1/profiles/me/skills", headers=candidate_headers, json={"skills": []}
                ).status_code
                == 200
            )
        expected_ids.append(candidate["id"])

    first = client.get(
        f"/api/v1/projects/{project['id']}/recommendations/candidates?offset=0&limit=2",
        headers=owner_headers,
    )
    second = client.get(
        f"/api/v1/projects/{project['id']}/recommendations/candidates?offset=2&limit=2",
        headers=owner_headers,
    )

    assert first.status_code == second.status_code == 200
    assert [item["profile"]["user_id"] for item in first.json()] == expected_ids[:2]
    assert [item["profile"]["user_id"] for item in second.json()] == expected_ids[2:]
    assert [item["score"] for item in first.json() + second.json()] == [0, 0, 0]
    assert all(item["matched_skill_ids"] == [] for item in first.json() + second.json())


def test_project_recommendation_query_count_does_not_grow_with_project_count(client, account):
    _, candidate_headers, _ = account("project-query-count-candidate@example.com")
    publish_profile(client, candidate_headers)
    _, owner_headers, _ = account("project-query-count-owner-one@example.com")
    make_project(client, owner_headers, title="One candidate query-count project")

    _, one_project_count = get_with_select_count(
        client, "/api/v1/recommendations/projects?limit=1", candidate_headers
    )
    for index in range(4):
        _, extra_owner_headers, _ = account(f"project-query-count-owner-{index + 2}@example.com")
        make_project(client, extra_owner_headers, title=f"Extra query-count project {index}")
    _, many_projects_count = get_with_select_count(
        client, "/api/v1/recommendations/projects?limit=1", candidate_headers
    )

    assert many_projects_count == one_project_count


def test_candidate_recommendation_query_count_does_not_grow_with_candidate_count(client, account):
    _, owner_headers, _ = account("candidate-query-count-owner@example.com", mode="project")
    project = make_project(client, owner_headers)
    _, first_candidate_headers, _ = account("candidate-query-count-one@example.com")
    publish_profile(client, first_candidate_headers)

    path = f"/api/v1/projects/{project['id']}/recommendations/candidates?limit=1"
    _, one_candidate_count = get_with_select_count(client, path, owner_headers)
    for index in range(4):
        _, candidate_headers, _ = account(f"candidate-query-count-extra-{index}@example.com")
        publish_profile(client, candidate_headers)
    _, many_candidates_count = get_with_select_count(client, path, owner_headers)

    assert many_candidates_count == one_candidate_count


def test_filtered_project_recommendations_keep_owner_swipe_and_membership_exclusions(client, account):
    developer, developer_headers, _ = account("filtered-project-developer@example.com")
    publish_profile(client, developer_headers)
    own_project = make_project(client, developer_headers, title="Own project", work_format="remote")

    passed_owner, passed_owner_headers, _ = account("filtered-passed-owner@example.com")
    passed_project = make_project(client, passed_owner_headers, title="Passed project", work_format="remote")
    member_owner, member_owner_headers, _ = account("filtered-member-owner@example.com")
    member_project = make_project(client, member_owner_headers, title="Joined project", work_format="remote")
    eligible_owner, eligible_owner_headers, _ = account("filtered-eligible-owner@example.com")
    eligible_project = make_project(
        client, eligible_owner_headers, title="Eligible project", work_format="remote"
    )
    wrong_skill_owner, wrong_skill_headers, _ = account("filtered-wrong-skill-owner@example.com")
    wrong_skill_project = make_project(
        client, wrong_skill_headers, skill=5, title="Wrong skill", work_format="remote"
    )
    wrong_format_owner, wrong_format_headers, _ = account("filtered-wrong-format-owner@example.com")
    wrong_format_project = make_project(
        client, wrong_format_headers, title="Wrong format", work_format="hybrid"
    )

    passed = client.put(
        f"/api/v1/projects/{passed_project['id']}/my-swipe",
        headers=developer_headers,
        json={"decision": "pass"},
    )
    assert passed.status_code == 200, passed.text
    membership_match = make_mutual_match(
        client, member_owner_headers, developer, developer_headers, member_project
    )
    joined = client.post(f"/api/v1/matches/{membership_match['id']}/join", headers=developer_headers)
    assert joined.status_code == 200, joined.text

    result = client.get(
        "/api/v1/recommendations/projects?role_id=1&skill_id=1&work_format=remote",
        headers=developer_headers,
    )

    assert result.status_code == 200, result.text
    assert [item["project"]["id"] for item in result.json()] == [eligible_project["id"]]
    assert developer["id"] == own_project["owner_id"]
    assert passed_owner["id"] == passed_project["owner_id"]
    assert wrong_skill_owner["id"] == wrong_skill_project["owner_id"]
    assert wrong_format_owner["id"] == wrong_format_project["owner_id"]
    assert eligible_owner["id"] == eligible_project["owner_id"]


def test_filtered_candidate_recommendations_keep_swipe_and_membership_exclusions(client, account):
    owner, owner_headers, _ = account("filtered-candidate-owner@example.com", mode="project")
    project = make_project(client, owner_headers, title="Hiring project", work_format="hybrid")

    passed, passed_headers, _ = account("filtered-candidate-passed@example.com")
    publish_profile(client, passed_headers, work_format="hybrid")
    member, member_headers, _ = account("filtered-candidate-member@example.com")
    publish_profile(client, member_headers, work_format="hybrid")
    eligible, eligible_headers, _ = account("filtered-candidate-eligible@example.com")
    publish_profile(client, eligible_headers, work_format="hybrid")
    wrong_skill, wrong_skill_headers, _ = account("filtered-candidate-wrong-skill@example.com")
    publish_profile(client, wrong_skill_headers, skill=5, work_format="hybrid")
    wrong_format, wrong_format_headers, _ = account("filtered-candidate-wrong-format@example.com")
    publish_profile(client, wrong_format_headers, work_format="remote")

    passed_result = client.put(
        f"/api/v1/projects/{project['id']}/candidates/{passed['id']}/swipe",
        headers=owner_headers,
        json={"decision": "pass"},
    )
    assert passed_result.status_code == 200, passed_result.text
    membership_match = make_mutual_match(client, owner_headers, member, member_headers, project)
    joined = client.post(f"/api/v1/matches/{membership_match['id']}/join", headers=member_headers)
    assert joined.status_code == 200, joined.text

    result = client.get(
        f"/api/v1/projects/{project['id']}/recommendations/candidates?role_id=1&skill_id=1&work_format=hybrid",
        headers=owner_headers,
    )

    assert result.status_code == 200, result.text
    assert [item["profile"]["user_id"] for item in result.json()] == [eligible["id"]]
    assert owner["id"] != eligible["id"]
    assert wrong_skill["id"] != eligible["id"]
    assert wrong_format["id"] != eligible["id"]


def test_match_read_reports_join_state_for_candidate_and_owner(client, account):
    _, owner_headers, _ = account("join-state-owner@example.com", mode="project")
    candidate, candidate_headers, _ = account("join-state-candidate@example.com")
    project = make_project(client, owner_headers)
    match = make_mutual_match(client, owner_headers, candidate, candidate_headers, project)

    for headers in (candidate_headers, owner_headers):
        listed = client.get("/api/v1/matches", headers=headers).json()
        detail = client.get(f"/api/v1/matches/{match['id']}", headers=headers)
        assert detail.status_code == 200
        assert next(item for item in listed if item["id"] == match["id"])["candidate_joined"] is False
        assert next(item for item in listed if item["id"] == match["id"])["candidate_can_join"] is True
        assert detail.json()["candidate_joined"] is False
        assert detail.json()["candidate_can_join"] is True
    assert client.post(f"/api/v1/matches/{match['id']}/join", headers=owner_headers).status_code == 403


def test_match_join_updates_list_and_detail_state(client, account, db):
    owner, owner_headers, _ = account("join-owner@example.com", mode="project")
    candidate, candidate_headers, _ = account("join-candidate@example.com")
    project = make_project(client, owner_headers)
    match = make_mutual_match(client, owner_headers, candidate, candidate_headers, project)
    path = f"/api/v1/matches/{match['id']}/join"

    assert client.post(path, headers=candidate_headers).status_code == 200
    assert client.post(path, headers=candidate_headers).status_code == 200
    assert db.scalar(select(func.count()).select_from(ProjectMember)) == 1
    assert (
        db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.type == "project_joined", Notification.recipient_id == owner["id"])
        )
        == 1
    )
    for headers in (candidate_headers, owner_headers):
        listed = client.get("/api/v1/matches", headers=headers).json()
        detail = client.get(f"/api/v1/matches/{match['id']}", headers=headers).json()
        assert next(item for item in listed if item["id"] == match["id"])["candidate_joined"] is True
        assert next(item for item in listed if item["id"] == match["id"])["candidate_can_join"] is False
        assert detail["candidate_joined"] is True
        assert detail["candidate_can_join"] is False


def test_match_join_state_disallows_closed_or_unpublished_project(client, account):
    _, owner_headers, _ = account("closed-join-owner@example.com", mode="project")
    candidate, candidate_headers, _ = account("closed-join-candidate@example.com")
    project = make_project(client, owner_headers)
    match = make_mutual_match(client, owner_headers, candidate, candidate_headers, project)
    status_path = f"/api/v1/projects/{project['id']}/status"
    join_path = f"/api/v1/matches/{match['id']}/join"

    assert client.patch(status_path, headers=owner_headers, json={"status": "closed"}).status_code == 200
    listed = client.get("/api/v1/matches", headers=candidate_headers).json()
    assert next(item for item in listed if item["id"] == match["id"])["candidate_joined"] is False
    assert next(item for item in listed if item["id"] == match["id"])["candidate_can_join"] is False
    assert client.post(join_path, headers=candidate_headers).status_code == 409

    assert client.patch(status_path, headers=owner_headers, json={"status": "open"}).status_code == 200
    hidden = client.put(
        f"/api/v1/projects/{project['id']}",
        headers=owner_headers,
        json={
            "title": project["title"],
            "description": project["description"],
            "skills": project["skills"],
            "role_ids": project["role_ids"],
            "kind": project["kind"],
            "work_format": project["work_format"],
            "commitment": project["commitment"],
            "website_url": project["website_url"],
            "logo_url": project["logo_url"],
            "visibility": "hidden",
        },
    )
    assert hidden.status_code == 200
    listed = client.get("/api/v1/matches", headers=candidate_headers).json()
    assert next(item for item in listed if item["id"] == match["id"])["candidate_can_join"] is False
    assert client.post(join_path, headers=candidate_headers).status_code == 404


def test_repeated_pass_is_idempotent_and_hides_project(client, account):
    _, owner_headers, _ = account("pass-owner@example.com", mode="project")
    _, candidate_headers, _ = account("pass-candidate@example.com")
    assert (
        client.patch(
            "/api/v1/profiles/me", headers=candidate_headers, json={"visibility": "published"}
        ).status_code
        == 200
    )
    project = make_project(client, owner_headers)
    path = f"/api/v1/projects/{project['id']}/my-swipe"

    first = client.put(path, headers=candidate_headers, json={"decision": "pass"})
    repeated = client.put(path, headers=candidate_headers, json={"decision": "pass"})

    assert first.status_code == repeated.status_code == 200
    assert first.json()["match"] is None and repeated.json()["match"] is None
    assert all(
        item["project"]["id"] != project["id"]
        for item in client.get("/api/v1/recommendations/projects", headers=candidate_headers).json()
    )


def test_unpublished_candidate_cannot_match(client, account):
    _, owner_headers, _ = account("private-owner@example.com", mode="project")
    candidate, _, _ = account("private-candidate@example.com")
    project = make_project(client, owner_headers)

    result = client.put(
        f"/api/v1/projects/{project['id']}/candidates/{candidate['id']}/swipe",
        headers=owner_headers,
        json={"decision": "like"},
    )

    assert result.status_code == 404


@pytest.mark.parametrize(
    ("status", "visibility"),
    [("open", "draft"), ("open", "hidden"), ("closed", "published"), ("blocked", "published")],
)
def test_owner_cannot_swipe_unavailable_project(client, account, db, status, visibility):
    _, owner_headers, _ = account(f"unavailable-owner-{status}-{visibility}@example.com", mode="project")
    candidate, _, _ = account(f"unavailable-candidate-{status}-{visibility}@example.com")
    project = make_project(client, owner_headers)
    stored_project = db.get(Project, project["id"])
    stored_project.status = status
    stored_project.visibility = visibility
    db.commit()

    result = client.put(
        f"/api/v1/projects/{project['id']}/candidates/{candidate['id']}/swipe",
        headers=owner_headers,
        json={"decision": "like"},
    )

    assert result.status_code == 409


def test_moderation_ownership_and_filtering(client, account, db):
    user, headers, _ = account("owner@example.com")
    _, other, _ = account("other@example.com")
    project = make_project(client, headers)
    path = f"/api/v1/projects/{project['id']}"
    assert client.patch(path + "/status", headers=other, json={"status": "closed"}).status_code == 403
    assert client.put(path + "/my-swipe", headers=headers, json={"decision": "like"}).status_code == 422
    assert len(client.get("/api/v1/projects?skill_id=1&role_id=1", headers=other).json()) == 1
    assert client.get("/api/v1/projects?skill_id=5", headers=other).json() == []
    db.get(User, user["id"]).is_admin = True
    db.commit()
    assert (
        client.patch(
            f"/api/v1/admin/projects/{project['id']}/status", headers=headers, json={"status": "blocked"}
        ).status_code
        == 200
    )
    assert client.get(path, headers=other).status_code == 404
    assert client.patch(path + "/status", headers=headers, json={"status": "open"}).status_code == 403
    assert client.get("/api/v1/projects", headers=other).json() == []


def test_health_openapi_and_local_swagger(client):
    assert client.get("/ping").json() == {"message": "pong"}
    health = client.get("/health")
    assert health.status_code == 200 and health.json()["status"] == "UP"
    assert health.json()["database"] in ("sqlite", "postgresql")
    assert client.get("/api/health").json()["status"] == "UP"
    assert client.get("/").json() == {
        "service": "matchmaker-api",
        "docs": "/docs",
        "health": "/health",
    }
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "/swagger-assets/swagger-ui-bundle.js" in docs.text
    assert "/swagger-assets/favicon-32x32.png" in docs.text
    assert client.get("/swagger-assets/swagger-ui-bundle.js").status_code == 200
    assert client.get("/swagger-assets/favicon-32x32.png").status_code == 200
    spec = client.get("/openapi.json").json()
    assert "/api/v1/auth/register" in spec["paths"]
    assert "/api/v1/projects/{project_id}/my-swipe" in spec["paths"]


def test_profile_compatibility_aliases(client, account):
    _, headers, _ = account("aliases@example.com")
    updated = client.patch("/api/v1/users/me", headers=headers, json={"first_name": "Егор"})
    assert updated.status_code == 200 and updated.json()["first_name"] == "Егор"
    skills = client.put(
        "/api/v1/users/me/skills", headers=headers, json={"skills": [{"skill_id": 1, "level": 4}]}
    )
    assert skills.status_code == 200 and skills.json()["skills"] == [{"skill_id": 1, "level": 4}]
