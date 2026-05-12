from sqlalchemy import Column, Integer, String, Boolean, Text
from sqlalchemy.orm import relationship

from app.database import Base


class ImageTemplate(Base):
    __tablename__ = "image_templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    lxd_alias = Column(String(256), nullable=False)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    servers = relationship("Server", secondary="image_template_servers", back_populates="image_templates")