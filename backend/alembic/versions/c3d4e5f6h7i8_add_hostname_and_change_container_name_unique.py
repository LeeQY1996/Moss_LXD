"""add hostname and change container_name unique constraint

Revision ID: c3d4e5f6h7i8
Revises: b2c3d4e5f6g7
Create Date: 2026-05-02 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c3d4e5f6h7i8"
down_revision: Union[str, None] = "b2c3d4e5f6g7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("servers", sa.Column("hostname", sa.String(128), nullable=True))

    op.execute("UPDATE servers SET hostname = 'node1' WHERE id = 1")

    op.drop_constraint("containers_container_name_key", "containers", type_="unique")
    op.create_unique_constraint("uq_container_name_server", "containers", ["container_name", "server_id"])


def downgrade() -> None:
    op.drop_constraint("uq_container_name_server", "containers", type_="unique")
    op.create_unique_constraint("containers_container_name_key", "containers", ["container_name"])
    op.drop_column("servers", "hostname")