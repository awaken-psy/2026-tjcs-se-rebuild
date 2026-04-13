"""add_user_lockout_and_profile_fields

Revision ID: 67b9938e21d1
Revises: f44d63c8a4df
Create Date: 2026-04-13 02:19:48.442405

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "67b9938e21d1"
down_revision: str | Sequence[str] | None = "f44d63c8a4df"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add user lockout fields per D-08
    op.add_column(
        "users",
        sa.Column(
            "failed_login_attempts", sa.Integer(), server_default="0", nullable=False
        ),
    )
    op.add_column("users", sa.Column("locked_until", sa.DateTime(), nullable=True))
    # Add profile fields per D-12
    op.add_column("users", sa.Column("bio", sa.String(length=500), nullable=True))
    # Add stat cache fields for performance optimization
    op.add_column(
        "users",
        sa.Column("capsules_created", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "users",
        sa.Column(
            "capsules_unlocked", sa.Integer(), server_default="0", nullable=False
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "capsules_collected", sa.Integer(), server_default="0", nullable=False
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "capsules_collected")
    op.drop_column("users", "capsules_unlocked")
    op.drop_column("users", "capsules_created")
    op.drop_column("users", "bio")
    op.drop_column("users", "locked_until")
    op.drop_column("users", "failed_login_attempts")
