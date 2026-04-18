"""add_admin_logs_table

Revision ID: 2b3c4d5e6f7a
Revises: 1a2068370950
Create Date: 2026-04-15 09:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '2b3c4d5e6f7a'
down_revision: Union[str, Sequence[str], None] = '1a2068370950'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: Add admin_logs table for audit trail."""
    # Create the adminactiontype enum type
    adminactiontype_enum = sa.Enum(
        'report_dismiss',
        'report_confirm_capsule_delete',
        'report_confirm_user_warn',
        'report_confirm_user_ban',
        'user_ban',
        'user_unban',
        name='adminactiontype'
    )
    adminactiontype_enum.create(op.get_bind(), checkfirst=True)

    # Create admin_logs table
    op.create_table(
        'admin_logs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('admin_id', sa.Integer(), nullable=False),
        sa.Column(
            'action_type',
            adminactiontype_enum,
            nullable=False
        ),
        sa.Column('target_type', sa.String(50), nullable=False),
        sa.Column('target_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['admin_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    # Create indexes for performance
    op.create_index(op.f('ix_admin_logs_admin_id'), 'admin_logs', ['admin_id'], unique=False)
    op.create_index(op.f('ix_admin_logs_created_at'), 'admin_logs', ['created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema: Remove admin_logs table."""
    op.drop_index(op.f('ix_admin_logs_created_at'), table_name='admin_logs')
    op.drop_index(op.f('ix_admin_logs_admin_id'), table_name='admin_logs')
    op.drop_table('admin_logs')
    # Note: We intentionally do not drop the enum type as it may be reused
