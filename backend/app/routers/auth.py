from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserStatus
from app.schemas.auth import RegisterRequest, LoginRequest, RefreshRequest, TokenResponse, RefreshResponse
from app.schemas.user import UserWithPermissions, ChangePasswordRequest, SetEmailRequest
from app.services.auth_service import register, login, LoginError
from app.services.user_service import change_password, set_email
from app.utils.security import decode_refresh_token, create_access_token
from app.middleware.rate_limit import check_rate_limit
from app.dependencies import get_current_user, require_approved_user

router = APIRouter()


@router.post("/register", response_model=UserWithPermissions)
async def register_endpoint(data: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    await check_rate_limit(request, "register", max_requests=5, window_seconds=3600)
    try:
        user = register(db, data)
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=str(e))
    user_data = UserWithPermissions.model_validate(user)
    accessible_ids = [s.id for s in user.accessible_servers]
    user_data.accessible_server_ids = accessible_ids
    return user_data


@router.post("/login", response_model=TokenResponse)
async def login_endpoint(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else None
    try:
        result = login(db, data.username, data.password, client_ip)
    except LoginError as e:
        from fastapi import HTTPException
        error_detail = {"message": str(e)}
        if e.remaining_attempts is not None:
            error_detail["remaining_attempts"] = e.remaining_attempts
        if e.retry_after is not None:
            error_detail["retry_after"] = e.retry_after
        raise HTTPException(status_code=401, detail=error_detail)
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail=str(e))
    return result


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_endpoint(data: RefreshRequest):
    payload = decode_refresh_token(data.refresh_token)
    if payload is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=401, detail="无效的刷新令牌")
    user_id = int(payload.get("sub"))
    access_token = create_access_token(user_id, payload.get("role", "user"))
    return RefreshResponse(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserWithPermissions)
async def me_endpoint(current_user: User = Depends(require_approved_user), db: Session = Depends(get_db)):
    user_data = UserWithPermissions.model_validate(current_user)
    accessible_ids = [s.id for s in current_user.accessible_servers]
    user_data.accessible_server_ids = accessible_ids
    return user_data


@router.post("/change-password")
async def change_password_endpoint(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        user = change_password(db, current_user, data.old_password, data.new_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"detail": "密码修改成功"}


@router.post("/set-email")
async def set_email_endpoint(
    data: SetEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = set_email(db, current_user, data.email)
    return {"detail": "邮箱设置成功"}