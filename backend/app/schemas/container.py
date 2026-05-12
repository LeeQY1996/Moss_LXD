from datetime import datetime

from pydantic import BaseModel

from app.models.container import ContainerStatus, ContainerMode


class ContainerCreate(BaseModel):
    server_id: int
    image_template_id: int
    display_name: str | None = None


class ContainerStartRequest(BaseModel):
    cpu_limit: float
    memory_limit: int
    mode: ContainerMode | None = None


class ContainerSwitchModeRequest(BaseModel):
    mode: ContainerMode
    cpu_limit: float | None = None
    memory_limit: int | None = None


class ContainerAdjustResourcesRequest(BaseModel):
    cpu_limit: float
    memory_limit: int


class ContainerCopyRequest(BaseModel):
    target_server_id: int
    display_name: str | None = None


class ContainerMigrateRequest(BaseModel):
    target_server_id: int
    display_name: str | None = None


class ContainerOut(BaseModel):
    id: int
    user_id: int
    server_id: int
    container_name: str
    display_name: str | None = None
    image: str
    status: ContainerStatus
    mode: ContainerMode
    cpu_limit: float
    memory_limit: int
    error_message: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    stopped_at: datetime | None = None
    username: str | None = None
    server_name: str | None = None

    class Config:
        from_attributes = True


class ContainerWithServerOut(ContainerOut):
    server_host: str | None = None


class ContainerAdminOut(ContainerOut):
    server_host: str | None = None