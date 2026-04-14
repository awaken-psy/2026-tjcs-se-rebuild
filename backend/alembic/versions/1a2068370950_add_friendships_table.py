"""add_friendships_table

Revision ID: 1a2068370950
Revises: c9ce0df44f99
Create Date: 2026-04-15 06:56:10.289635

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '1a2068370950'
down_revision: Union[str, Sequence[str], None] = 'c9ce0df44f99'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: Add friendships table for bidirectional friend relationships."""
    op.create_table(
        'friendships',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('requester_id', sa.Integer(), nullable=False),
        sa.Column('accepter_id', sa.Integer(), nullable=False),
        sa.Column(
            'status',
            sa.Enum('pending', 'accepted', 'rejected', name='friendshipstatus'),
            server_default='pending',
            nullable=False
        ),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['accepter_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['requester_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('requester_id', 'accepter_id', name='uq_friendship_pair')
    )
    op.create_index(op.f('ix_friendships_accepter_id'), 'friendships', ['accepter_id'], unique=False)
    op.create_index(op.f('ix_friendships_requester_id'), 'friendships', ['requester_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema: Remove friendships table."""
    op.drop_index(op.f('ix_friendships_requester_id'), table_name='friendships')
    op.drop_index(op.f('ix_friendships_accepter_id'), table_name='friendships')
    op.drop_table('friendships')
    # Note: We intentionally do not drop the enum type as it may be reused
