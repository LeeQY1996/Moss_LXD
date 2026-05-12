from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.user import User, UserStatus, UserRole
from app.models.operation_log import OperationLog
from app.schemas.auth import RegisterRequest
from app.utils.security import hash_password, verify_password, create_access_token, create_refresh_token
from app.middleware.login_lockout import (
    is_login_locked, record_login_failure, clear_login_lockout,
    get_remaining_attempts, should_lock_account,
    is_admin_temp_locked, get_admin_lockout_remaining,
    ADMIN_LOCKOUT_SECONDS,
)


def register(db: Session, data: RegisterRequest) -> User:
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise ValueError("用户名已存在")
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        password_plain=data.password,
        real_name=data.real_name,
        email=data.email,
        purpose=data.purpose,
        status=UserStatus.PENDING,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


class LoginError(ValueError):
    def __init__(self, message: str, remaining_attempts: int | None = None, retry_after: int | None = None):
        super().__init__(message)
        self.message = message
        self.remaining_attempts = remaining_attempts
        self.retry_after = retry_after


def login(db: Session, username: str, password: str, client_ip: str | None = None) -> dict:
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise LoginError("用户名或密码错误", remaining_attempts=None)

    if user.role == UserRole.ADMIN:
        return _login_admin(db, user, password, client_ip)
    else:
        return _login_user(db, user, password, client_ip)


def _login_admin(db: Session, user: User, password: str, client_ip: str | None) -> dict:
    if is_admin_temp_locked(user.id):
        ttl = get_admin_lockout_remaining(user.id) or ADMIN_LOCKOUT_SECONDS
        minutes = ttl // 60
        raise LoginError(f"登录尝试过于频繁，请 {minutes} 分钟后再试", retry_after=ttl)

    if not verify_password(password, user.password_hash):
        record_login_failure(user.id, is_admin=True)
        log = OperationLog(
            user_id=user.id,
            action="login_failed",
            target_type="user",
            target_id=user.id,
            detail={"reason": "管理员密码错误"},
            ip_address=client_ip,
        )
        db.add(log)
        db.commit()

        if is_admin_temp_locked(user.id):
            ttl = get_admin_lockout_remaining(user.id) or ADMIN_LOCKOUT_SECONDS
            minutes = ttl // 60
            raise LoginError(f"登录尝试过于频繁，请 {minutes} 分钟后再试", retry_after=ttl)

        remaining = get_remaining_attempts(user.id)
        raise LoginError(f"用户名或密码错误，还可尝试 {remaining} 次", remaining_attempts=remaining)

    if user.status != UserStatus.APPROVED:
        raise LoginError("账号已被禁用")

    clear_login_lockout(user.id)
    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id)
    log = OperationLog(
        user_id=user.id,
        action="login",
        target_type="user",
        target_id=user.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "must_change_password": user.must_change_password,
        "must_set_email": user.must_set_email,
    }


def _login_user(db: Session, user: User, password: str, client_ip: str | None) -> dict:
    if user.status == UserStatus.LOCKED:
        raise LoginError("账号已被锁定，请联系管理员解锁")

    if is_login_locked(user.id):
        user.status = UserStatus.LOCKED
        db.commit()
        clear_login_lockout(user.id)
        raise LoginError("账号已被锁定，请联系管理员解锁")

    if not verify_password(password, user.password_hash):
        record_login_failure(user.id)
        log = OperationLog(
            user_id=user.id,
            action="login_failed",
            target_type="user",
            target_id=user.id,
            detail={"reason": "密码错误"},
            ip_address=client_ip,
        )
        db.add(log)
        db.commit()
        if should_lock_account(user.id):
            user.status = UserStatus.LOCKED
            db.commit()
            clear_login_lockout(user.id)
            log2 = OperationLog(
                user_id=user.id,
                action="account_locked",
                target_type="user",
                target_id=user.id,
                detail={"reason": "连续错误5次"},
                ip_address=client_ip,
            )
            db.add(log2)
            db.commit()
            raise LoginError("账号已被锁定，请联系管理员解锁")
        remaining = get_remaining_attempts(user.id)
        raise LoginError(f"用户名或密码错误，还可尝试 {remaining} 次", remaining_attempts=remaining)

    if user.status != UserStatus.APPROVED:
        if user.status == UserStatus.PENDING:
            raise LoginError("账号待审批")
        elif user.status == UserStatus.REJECTED:
            raise LoginError("账号已被拒绝")
        else:
            raise LoginError("账号已被禁用")

    clear_login_lockout(user.id)
    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id)
    log = OperationLog(
        user_id=user.id,
        action="login",
        target_type="user",
        target_id=user.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "must_change_password": user.must_change_password,
        "must_set_email": user.must_set_email,
    }