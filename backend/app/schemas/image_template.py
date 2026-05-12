from pydantic import BaseModel


class ImageTemplateCreate(BaseModel):
    name: str
    lxd_alias: str
    description: str | None = None
    server_ids: list[int] = []


class ImageTemplateUpdate(BaseModel):
    name: str | None = None
    lxd_alias: str | None = None
    description: str | None = None
    is_active: bool | None = None
    server_ids: list[int] | None = None


class ImageTemplateOut(BaseModel):
    id: int
    name: str
    lxd_alias: str
    description: str | None = None
    is_active: bool
    server_ids: list[int] = []

    class Config:
        from_attributes = True