"""Add normalized role names for shared create-or-get behavior."""

import sqlalchemy as sa
from alembic import op

revision = "mm_20261218_08"
down_revision = "mm_20261203_07"
branch_labels = None
depends_on = None


def _normalized(name: str) -> str:
    return name.strip().casefold()


def upgrade():
    connection = op.get_bind()
    role_rows = connection.execute(sa.text("SELECT id, name FROM roles ORDER BY id")).mappings().all()
    seen: dict[str, list[int]] = {}
    for row in role_rows:
        seen.setdefault(_normalized(row["name"]), []).append(row["id"])
    duplicates = {name: ids for name, ids in seen.items() if len(ids) > 1}
    if duplicates:
        details = "; ".join(f"{name!r}: IDs {ids}" for name, ids in duplicates.items())
        raise RuntimeError(f"Cannot normalize duplicate role names; resolve these rows first: {details}")

    op.add_column("roles", sa.Column("normalized_name", sa.String(length=240), nullable=True))
    if role_rows:
        connection.execute(
            sa.text("UPDATE roles SET normalized_name = :normalized WHERE id = :id"),
            [{"normalized": _normalized(row["name"]), "id": row["id"]} for row in role_rows],
        )
    with op.batch_alter_table("roles") as batch:
        batch.alter_column("normalized_name", existing_type=sa.String(length=240), nullable=False)
    op.create_index("uq_roles_normalized_name", "roles", ["normalized_name"], unique=True)


def downgrade():
    op.drop_index("uq_roles_normalized_name", table_name="roles")
    with op.batch_alter_table("roles") as batch:
        batch.drop_column("normalized_name")
