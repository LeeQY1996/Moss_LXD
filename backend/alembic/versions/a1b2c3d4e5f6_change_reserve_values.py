"""change memory_reserve to bigint and update reserve values

Revision ID: a1b2c3d4e5f6
Revises: 69076e956132
Create Date: 2026-04-30 22:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "69076e956132"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Convert cpu_reserve from percentage (0.3) to fixed cores (16)
    op.execute("UPDATE servers SET cpu_reserve = 16 WHERE cpu_reserve < 1")

    # Convert memory_reserve from percentage (0.3) to bytes (16GB = 17179869184)
    op.execute("UPDATE servers SET memory_reserve = 17179869184 WHERE memory_reserve < 1")

    # Alter column type from Float to BigInteger
    op.alter_column('servers', 'memory_reserve',
                     existing_type=sa.Float(),
                     type_=sa.BigInteger(),
                     existing_nullable=False)


def downgrade() -> None:
    op.alter_column('servers', 'memory_reserve',
                     existing_type=sa.BigInteger(),
                     type_=sa.Float(),
                     existing_nullable=False)