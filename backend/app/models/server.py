import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, BigInteger, Boolean, Enum, DateTime
from sqlalchemy.orm import relationship

from app.database import Base


class ServerStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


class Server(Base):
    __tablename__ = "servers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), unique=True, nullable=False)
    host = Column(String(256), nullable=False)
    agent_port = Column(Integer, nullable=False, default=9100)
    agent_token = Column(String(256), nullable=False)
    cpu_total = Column(Float, nullable=False)
    memory_total = Column(BigInteger, nullable=False)
    cpu_reserve = Column(Float, nullable=False, default=16)
    memory_reserve = Column(BigInteger, nullable=False, default=17179869184)
    hostname = Column(String(128), nullable=True)
    image_remote = Column(String(128), nullable=True)
    port_range_start = Column(Integer, nullable=True)
    port_range_end = Column(Integer, nullable=True)
    status = Column(Enum(ServerStatus), nullable=False, default=ServerStatus.OFFLINE)
    is_management_server = Column(Boolean, nullable=False, default=False)
    last_heartbeat = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    containers = relationship("Container", back_populates="server", lazy="selectin")
    authorized_users = relationship(
        "User",
        secondary="user_servers",
        back_populates="accessible_servers",
        lazy="selectin",
    )
    image_templates = relationship(
        "ImageTemplate",
        secondary="image_template_servers",
        back_populates="servers",
        lazy="selectin",
    )

    @property
    def cpu_allocatable(self):
        return max(0, self.cpu_total - self.cpu_reserve)

    @property
    def memory_allocatable(self):
        return max(0, self.memory_total - self.memory_reserve)