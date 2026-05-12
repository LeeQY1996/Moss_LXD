from sqlalchemy.orm import Session
from sqlalchemy import text
import json

from app.models.user import User, UserStatus, UserRole
from app.models.operation_log import OperationLog
from app.models.user_server import user_servers
from app.schemas.user import ApproveRequest, RejectRequest, AdminCreateUserRequest
from app.services.redis_pubsub import publish_event
from app.utils.security import hash_password, verify_password


def approve_user(db: Session, user_id: int, data: ApproveRequest, admin_id: int, client_ip: str | None = None) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    if user.status != UserStatus.PENDING:
        raise ValueError("用户状态不允许审批")
    existing_ssh = db.query(User).filter(User.port_ssh == data.port_ssh, User.id != user_id).first()
    if existing_ssh:
        raise ValueError(f"SSH端口 {data.port_ssh} 已被占用")
    existing_jupyter = db.query(User).filter(User.port_jupyter == data.port_jupyter, User.id != user_id).first()
    if existing_jupyter:
        raise ValueError(f"Jupyter端口 {data.port_jupyter} 已被占用")
    user.status = UserStatus.APPROVED
    user.port_ssh = data.port_ssh
    user.port_jupyter = data.port_jupyter
    db.execute(text("DELETE FROM user_servers WHERE user_id = :uid"), {"uid": user_id})
    for server_id in data.server_ids:
        db.execute(user_servers.insert().values(user_id=user_id, server_id=server_id))
    log = OperationLog(
        user_id=admin_id,
        action="approve_user",
        target_type="user",
        target_id=user_id,
        detail={"port_ssh": data.port_ssh, "port_jupyter": data.port_jupyter, "server_ids": data.server_ids},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    publish_event("user:status_changed", {"id": user_id, "status": "approved", "accessible_server_ids": data.server_ids})
    return user


def reject_user(db: Session, user_id: int, data: RejectRequest, admin_id: int, client_ip: str | None = None) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    if user.status != UserStatus.PENDING:
        raise ValueError("用户状态不允许拒绝")
    user.status = UserStatus.REJECTED
    user.reject_reason = data.reason
    log = OperationLog(
        user_id=admin_id,
        action="reject_user",
        target_type="user",
        target_id=user_id,
        detail={"reason": data.reason},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    publish_event("user:status_changed", {"id": user_id, "status": "rejected", "reason": data.reason})
    return user


def disable_user(db: Session, user_id: int, admin_id: int, client_ip: str | None = None) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    if user.status == UserStatus.DISABLED:
        raise ValueError("用户已被禁用")
    user.status = UserStatus.DISABLED
    log = OperationLog(
        user_id=admin_id,
        action="disable_user",
        target_type="user",
        target_id=user_id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    publish_event("user:status_changed", {"id": user_id, "status": "disabled"})
    return user


def enable_user(db: Session, user_id: int, admin_id: int, client_ip: str | None = None) -> User:
    from app.middleware.login_lockout import clear_login_lockout
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    if user.status not in (UserStatus.DISABLED, UserStatus.LOCKED):
        raise ValueError("用户状态不允许启用")
    user.status = UserStatus.APPROVED
    clear_login_lockout(user.id)
    log = OperationLog(
        user_id=admin_id,
        action="enable_user",
        target_type="user",
        target_id=user_id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    publish_event("user:status_changed", {"id": user_id, "status": "approved"})
    return user


def get_users(db: Session, status_filter: str | None = None) -> list[User]:
    query = db.query(User)
    if status_filter:
        query = query.filter(User.status == UserStatus(status_filter))
    return query.order_by(User.created_at.desc()).all()


def delete_user(db: Session, user_id: int, admin_id: int, delete_containers: bool, client_ip: str | None = None) -> None:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    if user.role == UserRole.ADMIN:
        raise ValueError("不能删除管理员用户")

    username = user.username

    from app.models.container import Container

    if not delete_containers:
        container_count = db.query(Container).filter(Container.user_id == user_id).count()
        if container_count > 0:
            raise ValueError(f"该用户有 {container_count} 个容器，请先删除容器或选择同时删除容器")

        db.execute(text("DELETE FROM user_servers WHERE user_id = :uid"), {"uid": user_id})
        db.execute(text("UPDATE operation_logs SET user_id = NULL WHERE user_id = :uid"), {"uid": user_id})
    else:
        containers = db.query(Container).filter(Container.user_id == user_id).all()
        for c in containers:
            publish_event("container:deleted", {"id": c.id})
        db.execute(text("DELETE FROM containers WHERE user_id = :uid"), {"uid": user_id})
        db.execute(text("DELETE FROM user_servers WHERE user_id = :uid"), {"uid": user_id})
        db.execute(text("UPDATE operation_logs SET user_id = NULL WHERE user_id = :uid"), {"uid": user_id})

    db.expunge(user)
    db.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": user_id})
    db.execute(text("INSERT INTO operation_logs (user_id, action, target_type, target_id, detail, ip_address, created_at) VALUES (:admin_id, 'delete_user', 'user', :target_id, :detail, :ip, NOW())"), {
        "admin_id": admin_id,
        "target_id": user_id,
        "detail": json.dumps({"username": username, "delete_containers": delete_containers}),
        "ip": client_ip,
    })
    db.commit()
    publish_event("user:status_changed", {"id": user_id, "status": "deleted"})


def create_user_by_admin(db: Session, data: AdminCreateUserRequest, admin_id: int, client_ip: str | None = None) -> User:
    existing = db.query(User).filter(User.username == data.username).first()
    if existing:
        raise ValueError("用户名已存在")
    default_password = "123456"
    user = User(
        username=data.username,
        password_hash=hash_password(default_password),
        password_plain=default_password,
        status=UserStatus.APPROVED,
        must_change_password=True,
        must_set_email=True,
    )
    db.add(user)
    db.flush()
    for server_id in data.server_ids:
        db.execute(user_servers.insert().values(user_id=user.id, server_id=server_id))
    log = OperationLog(
        user_id=admin_id,
        action="create_user",
        target_type="user",
        target_id=0,
        detail={"username": data.username},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    return user


def admin_reset_password(db: Session, user_id: int, new_password: str, admin_id: int, client_ip: str | None = None) -> User:
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError("用户不存在")
    user.password_hash = hash_password(new_password)
    user.password_plain = new_password
    user.must_change_password = True
    log = OperationLog(
        user_id=admin_id,
        action="reset_password",
        target_type="user",
        target_id=user_id,
        detail={"username": user.username},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, old_password: str, new_password: str) -> User:
    if not verify_password(old_password, user.password_hash):
        raise ValueError("原密码错误")
    user.password_hash = hash_password(new_password)
    user.password_plain = new_password
    user.must_change_password = False
    db.commit()
    db.refresh(user)
    return user


def set_email(db: Session, user: User, email: str) -> User:
    user.email = email
    user.must_set_email = False
    db.commit()
    db.refresh(user)
    return user