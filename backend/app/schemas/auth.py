from pydantic import BaseModel


class RegisterRequest(BaseModel):
    username: str
    password: str
    real_name: str
    email: str
    purpose: str | None = None


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    must_change_password: bool = False
    must_set_email: bool = False


class RefreshResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"