from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin, get_current_user
from app.models.user import User, UserStatus
from app.models.container import Container
from app.models.server import Server
from app.models.image_template import ImageTemplate
from app.models.operation_log import OperationLog
from app.models.system_config import SystemConfig
from app.models.user_server import user_servers
from app.models.image_template_server import image_template_servers
from app.schemas.user import UserOut, UserListOut, ApproveRequest, RejectRequest, UserWithPermissions, UserUpdateRequest, AdminCreateUserRequest, AdminResetPasswordRequest
from app.schemas.server import ServerOut, ServerCreate, ServerUpdate, ServerStatusUpdate
from app.schemas.container import ContainerOut, ContainerAdminOut
from app.schemas.image_template import ImageTemplateCreate, ImageTemplateUpdate, ImageTemplateOut
from app.schemas.system_config import SystemConfigOut, SystemConfigUpdate
from app.schemas.operation_log import OperationLogOut
from app.services.user_service import approve_user, reject_user, disable_user, enable_user, get_users, delete_user, create_user_by_admin, admin_reset_password
from app.services.server_service import create_server, update_server, update_server_status, get_all_servers
from app.services.container_service import get_all_containers, force_stop_container, force_delete_container
from app.services.agent_client import AgentClient
from app.tasks.container_tasks import task_force_stop_container, task_force_delete_container

router = APIRouter()


@router.get("/users", response_model=list[UserListOut])
async def list_users(
    status: str | None = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = get_users(db, status)
    result = []
    for user in users:
        out = UserListOut.model_validate(user)
        out.accessible_server_ids = [s.id for s in user.accessible_servers]
        result.append(out)
    return result


@router.put("/users/{user_id}/approve", response_model=UserWithPermissions)
async def approve_user_endpoint(
    user_id: int,
    data: ApproveRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = approve_user(db, user_id, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result = UserWithPermissions.model_validate(user)
    result.accessible_server_ids = [s.id for s in user.accessible_servers]
    return result


@router.put("/users/{user_id}/reject", response_model=UserOut)
async def reject_user_endpoint(
    user_id: int,
    data: RejectRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = reject_user(db, user_id, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user


@router.put("/users/{user_id}/disable", response_model=UserOut)
async def disable_user_endpoint(
    user_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = disable_user(db, user_id, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user


@router.put("/users/{user_id}/enable", response_model=UserOut)
async def enable_user_endpoint(
    user_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = enable_user(db, user_id, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user


@router.put("/users/{user_id}", response_model=UserWithPermissions)
async def update_user_endpoint(
    user_id: int,
    data: UserUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")

    if data.real_name is not None:
        user.real_name = data.real_name

    if data.port_ssh is not None:
        existing_ssh = db.query(User).filter(User.port_ssh == data.port_ssh, User.id != user_id).first()
        if existing_ssh:
            raise HTTPException(status_code=400, detail=f"SSH端口 {data.port_ssh} 已被占用")
        user.port_ssh = data.port_ssh

    if data.port_jupyter is not None:
        existing_jupyter = db.query(User).filter(User.port_jupyter == data.port_jupyter, User.id != user_id).first()
        if existing_jupyter:
            raise HTTPException(status_code=400, detail=f"Jupyter端口 {data.port_jupyter} 已被占用")
        user.port_jupyter = data.port_jupyter

    if data.server_ids is not None:
        db.execute(user_servers.delete().where(user_servers.c.user_id == user_id))
        for server_id in data.server_ids:
            db.execute(user_servers.insert().values(user_id=user_id, server_id=server_id))

    log = OperationLog(
        user_id=admin.id,
        action="update_user",
        target_type="user",
        target_id=user_id,
        detail={"real_name": data.real_name, "port_ssh": data.port_ssh, "port_jupyter": data.port_jupyter, "server_ids": data.server_ids},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    result = UserWithPermissions.model_validate(user)
    result.accessible_server_ids = [s.id for s in user.accessible_servers]
    return result


@router.delete("/users/{user_id}")
async def delete_user_endpoint(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
    delete_containers: bool = False,
):
    try:
        delete_user(db, user_id, admin.id, delete_containers, None)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"detail": "用户已删除"}


@router.post("/users", response_model=UserListOut)
async def create_user_endpoint(
    data: AdminCreateUserRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = create_user_by_admin(db, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result = UserListOut.model_validate(user)
    result.accessible_server_ids = [s.id for s in user.accessible_servers]
    return result


@router.put("/users/{user_id}/reset-password", response_model=UserListOut)
async def reset_password_endpoint(
    user_id: int,
    data: AdminResetPasswordRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        user = admin_reset_password(db, user_id, data.new_password, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    result = UserListOut.model_validate(user)
    result.accessible_server_ids = [s.id for s in user.accessible_servers]
    return result


@router.get("/servers", response_model=list[ServerOut])
async def list_servers_admin(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return get_all_servers(db)


@router.post("/servers", response_model=ServerOut)
async def create_server_endpoint(
    data: ServerCreate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        server = create_server(db, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return server


@router.put("/servers/{server_id}", response_model=ServerOut)
async def update_server_endpoint(
    server_id: int,
    data: ServerUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        server = update_server(db, server_id, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return server


@router.put("/servers/{server_id}/status", response_model=ServerOut)
async def update_server_status_endpoint(
    server_id: int,
    data: ServerStatusUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        server = update_server_status(db, server_id, data, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return server


@router.get("/containers", response_model=list[ContainerAdminOut])
async def list_containers_admin(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    containers = get_all_containers(db)
    result = []
    for c in containers:
        out = ContainerAdminOut.model_validate(c)
        out.username = c.user.username if c.user else None
        out.server_name = c.server.name if c.server else None
        out.server_host = c.server.host if c.server else None
        result.append(out)
    return result


@router.post("/containers/{container_id}/force-stop", response_model=ContainerOut)
async def force_stop_container_endpoint(
    container_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = force_stop_container(db, container_id, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    from app.services.heartbeat_service import check_server_online
    if check_server_online(container.server_id):
        task_force_stop_container.delay(container.id)

    return container


@router.delete("/containers/{container_id}")
async def force_delete_container_endpoint(
    container_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = force_delete_container(db, container_id, admin.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    from app.services.heartbeat_service import check_server_online
    if check_server_online(container.server_id):
        task_force_delete_container.delay(container.id)

    return {"detail": "容器删除中"}


@router.get("/image-templates", response_model=list[ImageTemplateOut])
async def list_image_templates(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    templates = db.query(ImageTemplate).order_by(ImageTemplate.id).all()
    result = []
    for t in templates:
        out = ImageTemplateOut.model_validate(t)
        out.server_ids = [s.id for s in t.servers]
        result.append(out)
    return result


@router.post("/image-templates", response_model=ImageTemplateOut)
async def create_image_template(
    data: ImageTemplateCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    template = ImageTemplate(
        name=data.name,
        lxd_alias=data.lxd_alias,
        description=data.description,
    )
    if data.server_ids:
        servers = db.query(Server).filter(Server.id.in_(data.server_ids)).all()
        template.servers = servers
    db.add(template)
    db.commit()
    db.refresh(template)
    out = ImageTemplateOut.model_validate(template)
    out.server_ids = [s.id for s in template.servers]
    return out


@router.put("/image-templates/{template_id}", response_model=ImageTemplateOut)
async def update_image_template(
    template_id: int,
    data: ImageTemplateUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    template = db.query(ImageTemplate).filter(ImageTemplate.id == template_id).first()
    if template is None:
        raise HTTPException(status_code=404, detail="镜像模板不存在")
    update_data = data.model_dump(exclude_unset=True)
    server_ids = update_data.pop("server_ids", None)
    for key, value in update_data.items():
        setattr(template, key, value)
    if server_ids is not None:
        servers = db.query(Server).filter(Server.id.in_(server_ids)).all()
        template.servers = servers
    db.commit()
    db.refresh(template)
    out = ImageTemplateOut.model_validate(template)
    out.server_ids = [s.id for s in template.servers]
    return out


@router.delete("/image-templates/{template_id}")
async def delete_image_template(
    template_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    template = db.query(ImageTemplate).filter(ImageTemplate.id == template_id).first()
    if template is None:
        raise HTTPException(status_code=404, detail="镜像模板不存在")
    template.is_active = False
    db.commit()
    return {"detail": "已禁用"}


_REMOTE_PREFIXES = [
    "ubuntu-minimal-daily:", "ubuntu-minimal:", "ubuntu-daily:", "ubuntu:", "images:",
]


def _strip_remote_prefix(alias: str) -> str:
    for prefix in _REMOTE_PREFIXES:
        if alias.startswith(prefix):
            return alias[len(prefix):]
    return alias


@router.post("/sync-images")
async def sync_images_from_management_server(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    mgmt_server = db.query(Server).filter(Server.is_management_server == True).first()
    if mgmt_server is None:
        raise HTTPException(status_code=400, detail="未配置管理服务器")

    client = AgentClient(
        host=mgmt_server.host,
        port=mgmt_server.agent_port,
        token=mgmt_server.agent_token,
    )

    try:
        agent_images = await client.get_images()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"无法连接管理服务器Agent: {e}")

    existing_templates = db.query(ImageTemplate).all()
    existing_aliases = {}
    for t in existing_templates:
        existing_aliases[t.lxd_alias] = t

    servers_with_remote = db.query(Server).filter(
        Server.image_remote.isnot(None), Server.image_remote != ""
    ).all()

    created = 0
    updated = 0
    for img in agent_images:
        alias_names = [a for a in img.get("aliases", []) if a and not a.startswith("_")]
        if not alias_names:
            continue
        primary_alias = _strip_remote_prefix(alias_names[0])
        description = img.get("description", "")
        fingerprint = img.get("fingerprint", "")

        if primary_alias in existing_aliases:
            template = existing_aliases[primary_alias]
            if description and template.description != description:
                template.description = description
                updated += 1
            if mgmt_server not in template.servers:
                template.servers.append(mgmt_server)
            for s in servers_with_remote:
                if s not in template.servers:
                    template.servers.append(s)
        else:
            template = ImageTemplate(
                name=primary_alias,
                lxd_alias=primary_alias,
                description=description or primary_alias,
                is_active=True,
            )
            template.servers = [mgmt_server] + servers_with_remote
            db.add(template)
            created += 1

    db.commit()
    return {"created": created, "updated": updated, "total_images": len(agent_images)}


@router.get("/logs", response_model=list[OperationLogOut])
async def list_logs(
    user_id: int | None = None,
    server_id: int | None = None,
    action: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(OperationLog)
    if user_id is not None:
        query = query.filter(OperationLog.user_id == user_id)
    if server_id is not None:
        query = query.filter(OperationLog.target_id == server_id, OperationLog.target_type == "server")
    if action is not None:
        query = query.filter(OperationLog.action == action)
    if start_time is not None:
        query = query.filter(OperationLog.created_at >= start_time)
    if end_time is not None:
        query = query.filter(OperationLog.created_at <= end_time)
    return query.order_by(OperationLog.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/configs", response_model=list[SystemConfigOut])
async def list_configs(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(SystemConfig).all()


@router.put("/configs", response_model=list[SystemConfigOut])
async def update_configs(
    data: SystemConfigUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    for key, value in data.configs.items():
        config = db.query(SystemConfig).filter(SystemConfig.key == key).first()
        if config:
            config.value = value
        else:
            config = SystemConfig(key=key, value=value)
            db.add(config)
    db.commit()
    return db.query(SystemConfig).all()