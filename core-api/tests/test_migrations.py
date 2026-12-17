from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app.core.config import ROOT


def test_empty_database_upgrades_and_creates_catalog_indexes(tmp_path):
    database_path = tmp_path / "migration-test.db"
    engine = create_engine(f"sqlite:///{database_path}")
    config = Config(str(ROOT / "alembic.ini"))

    with engine.connect() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")

        expected = {
            "profiles": {"ix_profiles_visibility_role_work_format"},
            "projects": {"ix_projects_catalog"},
            "profile_skills": {"ix_profile_skills_skill_profile"},
            "project_skills": {"ix_project_skills_skill_project"},
            "project_roles": {"ix_project_roles_role_project"},
            "roles": {"uq_roles_normalized_name"},
            "saved_profiles": {"ix_saved_profiles_user_created"},
            "saved_projects": {"ix_saved_projects_user_created"},
            "swipes": {"ix_swipes_candidate_direction_project"},
            "project_members": {"ix_project_members_user_project"},
            "notifications": {
                "ix_notifications_recipient_created",
                "ix_notifications_recipient_read",
            },
        }
        inspector = inspect(connection)
        for table, expected_names in expected.items():
            actual_names = {index["name"] for index in inspector.get_indexes(table)}
            assert expected_names <= actual_names, (
                f"Missing indexes from {table}: {expected_names - actual_names}"
            )
        profile_columns = {column["name"]: column for column in inspector.get_columns("profiles")}
        assert "has_photo" in profile_columns
        assert str(profile_columns["has_photo"]["default"]).lower() in {"false", "0"}
        assert {column["name"] for column in inspector.get_columns("profile_photos")} == {
            "profile_id",
            "image_data",
        }
        photo_fk = inspector.get_foreign_keys("profile_photos")[0]
        assert photo_fk["referred_table"] == "profiles"
        assert photo_fk["options"]["ondelete"] == "CASCADE"
        role_columns = {column["name"]: column for column in inspector.get_columns("roles")}
        assert role_columns["normalized_name"]["nullable"] is False

        command.downgrade(config, "base")
        command.upgrade(config, "head")

    engine.dispose()


def test_role_identity_migration_stops_on_legacy_normalized_duplicates(tmp_path):
    database_path = tmp_path / "role-identity-migration.db"
    engine = create_engine(f"sqlite:///{database_path}")
    config = Config(str(ROOT / "alembic.ini"))

    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "mm_20261203_07")
        connection.execute(text("INSERT INTO roles (id, name) VALUES (1, 'QA'), (2, 'qa')"))

    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            try:
                command.upgrade(config, "head")
            except RuntimeError as error:
                assert "duplicate role names" in str(error)
                assert "IDs [1, 2]" in str(error)
            else:
                raise AssertionError("Migration should reject ambiguous role names")
    finally:
        engine.dispose()


def test_skill_identity_migration_merges_and_restores_relations(tmp_path):
    database_path = tmp_path / "skill-identity-migration.db"
    engine = create_engine(f"sqlite:///{database_path}")
    config = Config(str(ROOT / "alembic.ini"))

    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "mm_20261203_06")
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, username, email, hashed_password, is_active, is_verified, is_admin, token_version, onboarding_mode, created_at) "
                "VALUES (1, 'skill-owner', 'skill-owner@example.com', 'hash', 1, 1, 0, 0, 'developer', CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO users "
                "(id, username, email, hashed_password, is_active, is_verified, is_admin, token_version, onboarding_mode, created_at) "
                "VALUES (2, 'project-owner', 'project-owner@example.com', 'hash', 1, 1, 0, 0, 'project', CURRENT_TIMESTAMP)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO profiles (id, user_id, first_name, last_name, bio, experience, interests, role_id, visibility, work_format, has_photo) "
                "VALUES (1, 1, '', '', '', '', '', NULL, 'draft', 'remote', 0)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO projects (id, owner_id, title, description, status, created_at, updated_at, visibility, kind, work_format, commitment, website_url, logo_url) "
                "VALUES (1, 2, 'Project', 'Description', 'open', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 'draft', 'project', 'remote', 'flexible', NULL, NULL)"
            )
        )
        connection.execute(text("INSERT INTO skills (id, name) VALUES (1, 'Straße'), (2, 'STRASSE')"))
        connection.execute(
            text("INSERT INTO profile_skills (profile_id, skill_id, level) VALUES (1, 1, 2), (1, 2, 5)")
        )
        connection.execute(
            text("INSERT INTO project_skills (project_id, skill_id, weight) VALUES (1, 1, 3), (1, 2, 4)")
        )

        command.upgrade(config, "head")
        skills = connection.execute(text("SELECT id, name, normalized_name FROM skills")).mappings().all()
        assert skills == [{"id": 1, "name": "Straße", "normalized_name": "strasse"}]
        assert connection.execute(text("SELECT skill_id, level FROM profile_skills")).all() == [(1, 5)]
        assert connection.execute(text("SELECT skill_id, weight FROM project_skills")).all() == [(1, 4)]

        command.downgrade(config, "mm_20261203_06")
        assert connection.execute(text("SELECT id, name FROM skills ORDER BY id")).all() == [
            (1, "Straße"),
            (2, "STRASSE"),
        ]
        assert connection.execute(
            text("SELECT skill_id, level FROM profile_skills ORDER BY skill_id")
        ).all() == [
            (1, 2),
            (2, 5),
        ]
        assert connection.execute(
            text("SELECT skill_id, weight FROM project_skills ORDER BY skill_id")
        ).all() == [
            (1, 3),
            (2, 4),
        ]

    engine.dispose()
