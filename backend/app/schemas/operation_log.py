from datetime import datetime

from pydantic import BaseModel


class OperationLogOut(BaseModel):
    id: int
    user_id: int | None = None
    action: str
    target_type: str
    target_id: int
    detail: dict | None = None
    ip_address: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True