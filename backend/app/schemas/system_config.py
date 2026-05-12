from pydantic import BaseModel


class SystemConfigOut(BaseModel):
    key: str
    value: str

    class Config:
        from_attributes = True


class SystemConfigUpdate(BaseModel):
    configs: dict[str, str]