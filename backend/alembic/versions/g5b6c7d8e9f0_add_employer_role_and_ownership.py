"""add_employer_role_and_ownership

Revision ID: g5b6c7d8e9f0
Revises: f4a5b6c7d8e9
Create Date: 2026-08-11 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'g5b6c7d8e9f0'
down_revision: Union[str, None] = 'f4a5b6c7d8e9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add role column to users
    op.add_column('users', sa.Column('role', sa.String(length=20), server_default='student', nullable=False))
    
    # Add employer_id column to internships
    op.add_column('internships', sa.Column('employer_id', sa.UUID(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True))
    op.create_index(op.f('ix_internships_employer_id'), 'internships', ['employer_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_internships_employer_id'), table_name='internships')
    op.drop_column('internships', 'employer_id')
    op.drop_column('users', 'role')
