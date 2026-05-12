"""add image_template_servers association table

Revision ID: e5f6g7h8i9j0
Revises: d4e5f6g7h8i9
Create Date: 2026-05-02 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e5f6g7h8i9j0"
down_revision: Union[str, None] = "d4e5f6g7h8i9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "image_template_servers",
        sa.Column("image_template_id", sa.Integer(), sa.ForeignKey("image_templates.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("server_id", sa.Integer(), sa.ForeignKey("servers.id", ondelete="CASCADE"), primary_key=True),
    )
    op.execute(
        "INSERT INTO image_template_servers (image_template_id, server_id) "
        "SELECT it.id, s.id FROM image_templates it CROSS JOIN servers s WHERE it.is_active = TRUE"
    )


def downgrade() -> None:
    op.drop_table("image_template_servers")