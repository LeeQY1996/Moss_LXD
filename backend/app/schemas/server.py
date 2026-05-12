from datetime import datetime

from pydantic import BaseModel

from app.models.server import ServerStatus


class ServerCreate(BaseModel):
    name: str
    hostname: str | None = None
    host: str
    agent_port: int = 9100
    agent_token: str
    cpu_total: float
    memory_total: int
    cpu_reserve: float = 16
    memory_reserve: int = 17179869184
    image_remote: str | None = None
    port_range_start: int | None = None
    port_range_end: int | None = None
    is_management_server: bool = False


class ServerUpdate(BaseModel):
    name: str | None = None
    hostname: str | None = None
    host: str | None = None
    agent_port: int | None = None
    agent_token: str | None = None
    cpu_total: float | None = None
    memory_total: int | None = None
    cpu_reserve: float | None = None
    memory_reserve: int | None = None
    image_remote: str | None = None
    port_range_start: int | None = None
    port_range_end: int | None = None


class ServerStatusUpdate(BaseModel):
    status: ServerStatus


class ServerOut(BaseModel):
    id: int
    name: str
    hostname: str | None = None
    host: str
    agent_port: int
    cpu_total: float
    memory_total: int
    cpu_reserve: float
    memory_reserve: int
    image_remote: str | None = None
    port_range_start: int | None = None
    port_range_end: int | None = None
    status: ServerStatus
    is_management_server: bool
    last_heartbeat: datetime | None = None
    created_at: datetime
    cpu_allocated: float | None = None
    memory_allocated: int | None = None
    cpu_allocatable: float | None = None
    memory_allocatable: int | None = None
    container_count: int | None = None

    class Config:
        from_attributes = True


class ServerResourceOut(BaseModel):
    id: int
    name: str
    status: ServerStatus
    cpu_total: float
    cpu_reserve: float
    memory_total: int
    memory_reserve: int
    cpu_allocatable: float
    memory_allocatable: int
    cpu_allocated: float
    memory_allocated: int
    cpu_available: float
    memory_available: int


class ContainerResourceInfo(BaseModel):
    id: int
    container_name: str
    username: str = ""
    status: str
    mode: str
    cpu_limit: float
    memory_limit: int
    cpu_actual_usage_percent: float | None = None
    memory_actual_usage_bytes: int | None = None


class ServerResourcesResponse(BaseModel):
    server: ServerOut
    allocatable: dict
    allocated: dict
    available: dict
    realtime: dict | None = None
    containers: list[ContainerResourceInfo]