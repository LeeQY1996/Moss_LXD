from sqlalchemy import Column, Integer, ForeignKey, Table

from app.database import Base

image_template_servers = Table(
    "image_template_servers",
    Base.metadata,
    Column("image_template_id", Integer, ForeignKey("image_templates.id", ondelete="CASCADE"), primary_key=True),
    Column("server_id", Integer, ForeignKey("servers.id", ondelete="CASCADE"), primary_key=True),
)