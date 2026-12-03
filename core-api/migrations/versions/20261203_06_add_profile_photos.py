"""Add normalized profile photos."""

import sqlalchemy as sa
from alembic import op

revision = "mm_20261203_06"
down_revision = "mm_20261115_05"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("profiles") as batch:
        batch.add_column(sa.Column("has_photo", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "profile_photos",
        sa.Column("profile_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), nullable=False),
        sa.Column("image_data", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(["profile_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("profile_id"),
    )


def downgrade():
    op.drop_table("profile_photos")
    with op.batch_alter_table("profiles") as batch:
        batch.drop_column("has_photo")
