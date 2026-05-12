from datetime import datetime

from pydantic import BaseModel

from app.models.user import UserStatus, UserRole


class UserBase(BaseModel):
    username: str
    real_name: str | None = None
    email: str | None = None


class UserOut(UserBase):
    id: int
    status: UserStatus
    role: UserRole
    purpose: str | None = None
    reject_reason: str | None = None
    port_ssh: int | None = None
    port_jupyter: int | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class UserWithPermissions(UserOut):
    accessible_server_ids: list[int] = []
    must_change_password: bool = False
    must_set_email: bool = False


class UserListOut(BaseModel):
    id: int
    username: str
    real_name: str | None = None
    email: str | None = None
    status: UserStatus
    role: UserRole
    port_ssh: int | None = None
    port_jupyter: int | None = None
    accessible_server_ids: list[int] = []
    password_plain: str | None = None
    must_change_password: bool = False
    must_set_email: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class ApproveRequest(BaseModel):
    port_ssh: int
    port_jupyter: int
    server_ids: list[int]


class RejectRequest(BaseModel):
    reason: str


class UserUpdateRequest(BaseModel):
    real_name: str | None = None
    port_ssh: int | None = None
    port_jupyter: int | None = None
    server_ids: list[int] | None = None


class AdminCreateUserRequest(BaseModel):
    username: str
    server_ids: list[int] = []


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class AdminResetPasswordRequest(BaseModel):
    new_password: str


class SetEmailRequest(BaseModel):
    email: str