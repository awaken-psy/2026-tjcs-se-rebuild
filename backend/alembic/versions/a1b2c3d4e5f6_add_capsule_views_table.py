"""add_capsule_views_table

Revision ID: a1b2c3d4e5f6
Revises: 67b9938e21d1
Create Date: 2026-04-13 21:14:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "67b9938e21d1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema: add capsule_views table for view tracking with debounce."""
    op.create_table(
        "capsule_views",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("capsule_id", sa.Integer(), nullable=False),
        sa.Column(
            "viewed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["capsule_id"],
            ["capsules.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "capsule_id",
            name="uq_capsule_view_user_capsule",
        ),
    )

    # Explicit index for stats queries filtering by capsule_id
    op.create_index(
        "idx_capsule_views_capsule_id",
        "capsule_views",
        ["capsule_id"],
    )


def downgrade() -> None:
    """Downgrade schema: remove capsule_views table."""
    op.drop_index("idx_capsule_views_capsule_id", "capsule_views")
    op.drop_table("capsule_views")
