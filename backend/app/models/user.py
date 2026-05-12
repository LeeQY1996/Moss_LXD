import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Enum, Text, DateTime, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


class UserStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    DISABLED = "disabled"
    LOCKED = "locked"


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    password_plain = Column(String(128), nullable=True)
    real_name = Column(String(64), nullable=True)
    email = Column(String(128), nullable=True)
    purpose = Column(Text, nullable=True)
    must_change_password = Column(Boolean, nullable=False, default=False)
    must_set_email = Column(Boolean, nullable=False, default=False)
    status = Column(Enum(UserStatus), nullable=False, default=UserStatus.PENDING)
    reject_reason = Column(Text, nullable=True)
    port_ssh = Column(Integer, nullable=True, unique=True)
    port_jupyter = Column(Integer, nullable=True, unique=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.USER)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    containers = relationship("Container", back_populates="user", lazy="selectin")
    accessible_servers = relationship(
        "Server",
        secondary="user_servers",
        back_populates="authorized_users",
        lazy="selectin",
    )