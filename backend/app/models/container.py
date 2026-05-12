import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, BigInteger, Enum, DateTime, ForeignKey, UniqueConstraint, Text
from sqlalchemy.orm import relationship

from app.database import Base


class ContainerStatus(str, enum.Enum):
    CREATING = "creating"
    STOPPED = "stopped"
    RUNNING = "running"
    DELETING = "deleting"
    ERROR = "error"
    COPYING = "copying"
    MIGRATING = "migrating"


class ContainerMode(str, enum.Enum):
    STOPPED = "stopped"
    COMPUTE = "compute"
    FILE_TRANSFER = "file_transfer"


class Container(Base):
    __tablename__ = "containers"
    __table_args__ = (
        UniqueConstraint("user_id", "server_id", name="uq_user_server"),
        UniqueConstraint("container_name", "server_id", name="uq_container_name_server"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    server_id = Column(Integer, ForeignKey("servers.id"), nullable=False, index=True)
    container_name = Column(String(128), nullable=False)
    display_name = Column(String(128), nullable=True)
    image = Column(String(256), nullable=False)
    status = Column(Enum(ContainerStatus), nullable=False, default=ContainerStatus.CREATING)
    mode = Column(Enum(ContainerMode), nullable=False, default=ContainerMode.STOPPED)
    cpu_limit = Column(Float, nullable=False, default=0)
    memory_limit = Column(BigInteger, nullable=False, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    stopped_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="containers")
    server = relationship("Server", back_populates="containers")