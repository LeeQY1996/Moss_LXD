from sqlalchemy import Column, String, Text

from app.database import Base


class SystemConfig(Base):
    __tablename__ = "system_configs"

    key = Column(String(128), primary_key=True)
    value = Column(Text, nullable=False)