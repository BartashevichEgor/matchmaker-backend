"""Normalize skill identity and merge legacy case variants."""

from collections import defaultdict

import sqlalchemy as sa
from alembic import op

revision = "mm_20261203_07"
down_revision = "mm_20261203_06"
branch_labels = None
depends_on = None


def _normalized(name: str) -> str:
    return name.strip().casefold()


def upgrade():
    op.add_column("skills", sa.Column("normalized_name", sa.String(length=240), nullable=True))
    op.create_table(
        "skill_casefold_backup",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("normalized_name", sa.String(length=240), nullable=False),
    )
    op.create_table(
        "profile_skill_casefold_backup",
        sa.Column("profile_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("skill_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("profile_id", "skill_id"),
    )
    op.create_table(
        "project_skill_casefold_backup",
        sa.Column("project_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("skill_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("weight", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("project_id", "skill_id"),
    )

    connection = op.get_bind()
    skill_rows = connection.execute(sa.text("SELECT id, name FROM skills ORDER BY id")).mappings().all()
    groups = defaultdict(list)
    for row in skill_rows:
        groups[_normalized(row["name"])].append(row)

    for normalized_name, rows in groups.items():
        connection.execute(
            sa.text("UPDATE skills SET normalized_name = :normalized WHERE id = :id"),
            [{"normalized": normalized_name, "id": row["id"]} for row in rows],
        )
        if len(rows) < 2:
            continue

        skill_ids = [row["id"] for row in rows]
        canonical_id = skill_ids[0]
        op.bulk_insert(
            sa.table(
                "skill_casefold_backup",
                sa.column("id"),
                sa.column("name"),
                sa.column("normalized_name"),
            ),
            [{"id": row["id"], "name": row["name"], "normalized_name": normalized_name} for row in rows],
        )
        profile_rows = (
            connection.execute(
                sa.text(
                    "SELECT profile_id, skill_id, level FROM profile_skills WHERE skill_id IN :ids"
                ).bindparams(sa.bindparam("ids", expanding=True)),
                {"ids": skill_ids},
            )
            .mappings()
            .all()
        )
        project_rows = (
            connection.execute(
                sa.text(
                    "SELECT project_id, skill_id, weight FROM project_skills WHERE skill_id IN :ids"
                ).bindparams(sa.bindparam("ids", expanding=True)),
                {"ids": skill_ids},
            )
            .mappings()
            .all()
        )
        if profile_rows:
            op.bulk_insert(
                sa.table(
                    "profile_skill_casefold_backup",
                    sa.column("profile_id"),
                    sa.column("skill_id"),
                    sa.column("level"),
                ),
                [dict(row) for row in profile_rows],
            )
        if project_rows:
            op.bulk_insert(
                sa.table(
                    "project_skill_casefold_backup",
                    sa.column("project_id"),
                    sa.column("skill_id"),
                    sa.column("weight"),
                ),
                [dict(row) for row in project_rows],
            )

        profile_values = {}
        for row in profile_rows:
            profile_values[row["profile_id"]] = max(profile_values.get(row["profile_id"], 0), row["level"])
        project_values = {}
        for row in project_rows:
            project_values[row["project_id"]] = max(project_values.get(row["project_id"], 0), row["weight"])

        connection.execute(
            sa.text("DELETE FROM profile_skills WHERE skill_id IN :ids").bindparams(
                sa.bindparam("ids", expanding=True)
            ),
            {"ids": skill_ids},
        )
        connection.execute(
            sa.text("DELETE FROM project_skills WHERE skill_id IN :ids").bindparams(
                sa.bindparam("ids", expanding=True)
            ),
            {"ids": skill_ids},
        )
        if profile_values:
            connection.execute(
                sa.text(
                    "INSERT INTO profile_skills (profile_id, skill_id, level) "
                    "VALUES (:profile_id, :skill_id, :level)"
                ),
                [
                    {"profile_id": profile_id, "skill_id": canonical_id, "level": level}
                    for profile_id, level in profile_values.items()
                ],
            )
        if project_values:
            connection.execute(
                sa.text(
                    "INSERT INTO project_skills (project_id, skill_id, weight) "
                    "VALUES (:project_id, :skill_id, :weight)"
                ),
                [
                    {"project_id": project_id, "skill_id": canonical_id, "weight": weight}
                    for project_id, weight in project_values.items()
                ],
            )
        connection.execute(
            sa.text("DELETE FROM skills WHERE id IN :ids").bindparams(sa.bindparam("ids", expanding=True)),
            {"ids": skill_ids[1:]},
        )

    with op.batch_alter_table("skills") as batch:
        batch.alter_column("normalized_name", existing_type=sa.String(length=240), nullable=False)
    op.create_index("uq_skills_normalized_name", "skills", ["normalized_name"], unique=True)


def downgrade():
    connection = op.get_bind()
    backed_up_skills = (
        connection.execute(sa.text("SELECT id, name FROM skill_casefold_backup ORDER BY id")).mappings().all()
    )
    groups = defaultdict(list)
    for row in backed_up_skills:
        groups[_normalized(row["name"])].append(row)
    canonical_ids = [rows[0]["id"] for rows in groups.values()]

    if canonical_ids:
        connection.execute(
            sa.text("DELETE FROM profile_skills WHERE skill_id IN :ids").bindparams(
                sa.bindparam("ids", expanding=True)
            ),
            {"ids": canonical_ids},
        )
        connection.execute(
            sa.text("DELETE FROM project_skills WHERE skill_id IN :ids").bindparams(
                sa.bindparam("ids", expanding=True)
            ),
            {"ids": canonical_ids},
        )
    profile_rows = (
        connection.execute(sa.text("SELECT profile_id, skill_id, level FROM profile_skill_casefold_backup"))
        .mappings()
        .all()
    )
    project_rows = (
        connection.execute(sa.text("SELECT project_id, skill_id, weight FROM project_skill_casefold_backup"))
        .mappings()
        .all()
    )
    op.drop_index("uq_skills_normalized_name", table_name="skills")
    with op.batch_alter_table("skills") as batch:
        batch.drop_column("normalized_name")
    if canonical_ids:
        for rows in groups.values():
            for row in rows:
                connection.execute(
                    sa.text("UPDATE skills SET name = :name WHERE id = :id"),
                    {"name": row["name"], "id": row["id"]},
                )
            duplicates = rows[1:]
            if duplicates:
                connection.execute(
                    sa.text("INSERT INTO skills (id, name) VALUES (:id, :name)"),
                    [{"id": row["id"], "name": row["name"]} for row in duplicates],
                )
        if profile_rows:
            connection.execute(
                sa.text(
                    "INSERT INTO profile_skills (profile_id, skill_id, level) "
                    "VALUES (:profile_id, :skill_id, :level)"
                ),
                [dict(row) for row in profile_rows],
            )
        if project_rows:
            connection.execute(
                sa.text(
                    "INSERT INTO project_skills (project_id, skill_id, weight) "
                    "VALUES (:project_id, :skill_id, :weight)"
                ),
                [dict(row) for row in project_rows],
            )

    op.drop_table("project_skill_casefold_backup")
    op.drop_table("profile_skill_casefold_backup")
    op.drop_table("skill_casefold_backup")
