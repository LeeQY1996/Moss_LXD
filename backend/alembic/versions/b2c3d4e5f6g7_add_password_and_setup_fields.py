"""add password and setup fields

Revision ID: b2c3d4e5f6g7
Revises: a1b2c3d4e5f6
Create Date: 2026-05-01 15:00:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "b2c3d4e5f6g7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('password_plain', sa.String(length=128), nullable=True))
    op.add_column('users', sa.Column('must_change_password', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('users', sa.Column('must_set_email', sa.Boolean(), nullable=False, server_default='false'))
    op.alter_column('users', 'real_name', existing_type=sa.String(length=64), nullable=True)
    op.alter_column('users', 'email', existing_type=sa.String(length=128), nullable=True)


def downgrade() -> None:
    op.drop_column('users', 'must_set_email')
    op.drop_column('users', 'must_change_password')
    op.drop_column('users', 'password_plain')
