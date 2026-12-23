"""add notifications unread index

Revision ID: c41d7e5a90b2
Revises: 9f2a18f3edeb
Create Date: 2026-12-23 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c41d7e5a90b2'
down_revision: Union[str, Sequence[str], None] = '9f2a18f3edeb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_notifications_recipient_read_state', 'notifications', ['recipient_id', 'read_state'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_notifications_recipient_read_state', table_name='notifications')
