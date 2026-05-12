from pydantic import BaseModel


class ContainerHeartbeat(BaseModel):
    name: str
    status: str
    cpu_limit: float
    memory_limit_bytes: int
    cpu_actual_usage_percent: float | None = None
    memory_actual_usage_bytes: int | None = None


class HeartbeatRequest(BaseModel):
    server_id: int
    timestamp: str
    cpu_total: float
    memory_total: int
    cpu_usage_percent: float
    memory_used_bytes: int
    load_average: list[float]
    containers: list[ContainerHeartbeat]