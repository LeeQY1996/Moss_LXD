"""add copying and migrating status to container enum

Revision ID: g7h8i9j0k1l2
Revises: f6g7h8i9j0k1
Create Date: 2026-05-05 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op

revision: str = "g7h8i9j0k1l2"
down_revision: Union[str, None] = "f6g7h8i9j0k1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE containerstatus ADD VALUE IF NOT EXISTS 'copying'")
    op.execute("ALTER TYPE containerstatus ADD VALUE IF NOT EXISTS 'migrating'")


def downgrade() -> None:
    pass