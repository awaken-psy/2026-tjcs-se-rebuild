"""add_capsule_soft_delete_and_stats

Revision ID: e6da890997ff
Revises: a1b2c3d4e5f6
Create Date: 2026-04-14 00:13:21.515831

Phase 3: Add soft delete, stats counters, elevation, and tags to capsules.
Per D-24 (soft delete), D-20/D-21 (stats tracking), D-15 (elevation), D-11 (tags).
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "e6da890997ff"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add soft delete, stats, elevation, and tags columns to capsules table."""
    # Soft delete columns
    op.add_column(
        "capsules",
        sa.Column("is_deleted", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "capsules",
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Statistics counters
    op.add_column(
        "capsules",
        sa.Column("views_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "capsules",
        sa.Column("likes_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "capsules",
        sa.Column("unlocks_count", sa.Integer(), server_default="0", nullable=False),
    )

    # Additional fields
    op.add_column(
        "capsules",
        sa.Column("elevation", sa.Float(), nullable=True),
    )
    op.add_column(
        "capsules",
        sa.Column("tags", sa.String(), nullable=True),
    )

    # Extend title and content limits
    op.alter_column(
        "capsules",
        "title",
        existing_type=sa.VARCHAR(length=100),
        type_=sa.String(length=200),
        existing_nullable=False,
    )
    op.alter_column(
        "capsules",
        "content",
        existing_type=sa.VARCHAR(length=1000),
        type_=sa.String(length=2000),
        existing_nullable=True,
    )

    # Make timestamps timezone-aware for consistency
    op.alter_column(
        "capsules",
        "created_at",
        existing_type=sa.DateTime(),
        type_=sa.DateTime(timezone=True),
        nullable=False,
        existing_server_default=sa.text("now()"),
    )
    op.alter_column(
        "capsules",
        "updated_at",
        existing_type=sa.DateTime(),
        type_=sa.DateTime(timezone=True),
        existing_nullable=True,
    )


def downgrade() -> None:
    """Remove soft delete, stats, elevation, and tags columns from capsules table."""
    # Restore timestamp types
    op.alter_column(
        "capsules",
        "updated_at",
        existing_type=sa.DateTime(timezone=True),
        type_=sa.DateTime(),
        existing_nullable=True,
    )
    op.alter_column(
        "capsules",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=sa.DateTime(),
        nullable=True,
        existing_server_default=sa.text("now()"),
    )

    # Restore column limits
    op.alter_column(
        "capsules",
        "content",
        existing_type=sa.String(length=2000),
        type_=sa.VARCHAR(length=1000),
        existing_nullable=True,
    )
    op.alter_column(
        "capsules",
        "title",
        existing_type=sa.String(length=200),
        type_=sa.VARCHAR(length=100),
        existing_nullable=False,
    )

    # Remove additional fields
    op.drop_column("capsules", "tags")
    op.drop_column("capsules", "elevation")

    # Remove statistics counters
    op.drop_column("capsules", "unlocks_count")
    op.drop_column("capsules", "likes_count")
    op.drop_column("capsules", "views_count")

    # Remove soft delete columns
    op.drop_column("capsules", "deleted_at")
    op.drop_column("capsules", "is_deleted")
