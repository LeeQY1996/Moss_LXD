from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_approved_user
from app.models.user import User
from app.models.container import Container, ContainerStatus
from app.models.server import Server
from app.models.operation_log import OperationLog
from app.schemas.container import ContainerCreate, ContainerStartRequest, ContainerSwitchModeRequest, ContainerAdjustResourcesRequest, ContainerCopyRequest, ContainerMigrateRequest, ContainerOut, ContainerWithServerOut
from app.schemas.operation_log import OperationLogOut
from app.services.container_service import (
    create_container, start_container, stop_container,
    switch_mode, adjust_container_resources, delete_container, get_user_containers, get_container_by_id,
    copy_container, migrate_container,
)
from app.tasks.container_tasks import (
    task_create_container, task_start_container, task_stop_container,
    task_switch_mode, task_adjust_resources, task_delete_container,
    task_restart_container, task_copy_container, task_migrate_container,
)
from app.services.heartbeat_service import check_server_online

router = APIRouter()


@router.post("", response_model=ContainerOut, status_code=202)
async def create_container_endpoint(
    data: ContainerCreate,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = create_container(db, current_user.id, data, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not check_server_online(container.server_id):
        raise HTTPException(status_code=503, detail="服务器 Agent 离线")

    task_create_container.delay(container.id)
    return container


@router.get("", response_model=list[ContainerWithServerOut])
async def list_containers(
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    containers = get_user_containers(db, current_user.id)
    result = []
    for c in containers:
        out = ContainerWithServerOut.model_validate(c)
        out.username = c.user.username if c.user else None
        out.server_name = c.server.name if c.server else None
        out.server_host = c.server.host if c.server else None
        result.append(out)
    return result


@router.get("/logs", response_model=list[OperationLogOut])
async def get_my_logs(
    limit: int = Query(default=10, le=50),
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(OperationLog)
        .filter(OperationLog.user_id == current_user.id)
        .order_by(OperationLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return logs


@router.get("/{container_id}", response_model=ContainerWithServerOut)
async def get_container_endpoint(
    container_id: int,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    container = get_container_by_id(db, container_id)
    if container is None:
        raise HTTPException(status_code=404, detail="容器不存在")
    if container.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问此容器")
    out = ContainerWithServerOut.model_validate(container)
    out.username = container.user.username if container.user else None
    out.server_name = container.server.name if container.server else None
    out.server_host = container.server.host if container.server else None
    return out


@router.post("/{container_id}/start", response_model=ContainerOut)
async def start_container_endpoint(
    container_id: int,
    data: ContainerStartRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = start_container(db, container_id, current_user.id, data, client_ip)
    except ValueError as e:
        status_code = 409 if "资源不足" in str(e) else 400
        raise HTTPException(status_code=status_code, detail=str(e))

    if not check_server_online(container.server_id):
        raise HTTPException(status_code=503, detail="服务器 Agent 离线")

    task_start_container.delay(container.id)
    return container


@router.post("/{container_id}/stop", response_model=ContainerOut)
async def stop_container_endpoint(
    container_id: int,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = stop_container(db, container_id, current_user.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if check_server_online(container.server_id):
        task_stop_container.delay(container.id)

    return container


@router.post("/{container_id}/switch-mode", response_model=ContainerOut)
async def switch_mode_endpoint(
    container_id: int,
    data: ContainerSwitchModeRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = switch_mode(db, container_id, current_user.id, data, client_ip)
    except ValueError as e:
        status_code = 409 if "资源不足" in str(e) else 400
        raise HTTPException(status_code=status_code, detail=str(e))

    if not check_server_online(container.server_id):
        raise HTTPException(status_code=503, detail="服务器 Agent 离线")

    task_switch_mode.delay(container.id)
    return container


@router.patch("/{container_id}/resources", response_model=ContainerOut)
async def adjust_resources_endpoint(
    container_id: int,
    data: ContainerAdjustResourcesRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = adjust_container_resources(db, container_id, current_user.id, data, client_ip)
    except ValueError as e:
        status_code = 409 if "资源不足" in str(e) else 400
        raise HTTPException(status_code=status_code, detail=str(e))

    if not check_server_online(container.server_id):
        raise HTTPException(status_code=503, detail="服务器 Agent 离线")

    task_adjust_resources.delay(container.id)
    return container


@router.post("/{container_id}/restart", response_model=ContainerOut)
async def restart_container_endpoint(
    container_id: int,
    data: ContainerStartRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = stop_container(db, container_id, current_user.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not check_server_online(container.server_id):
        raise HTTPException(status_code=503, detail="服务器 Agent 离线")

    try:
        container = start_container(db, container_id, current_user.id, data, client_ip)
    except ValueError as e:
        status_code = 409 if "资源不足" in str(e) else 400
        raise HTTPException(status_code=status_code, detail=str(e))

    task_restart_container.delay(container.id)
    return container


@router.post("/{container_id}/copy", response_model=ContainerOut)
async def copy_container_endpoint(
    container_id: int,
    data: ContainerCopyRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        target = copy_container(db, current_user.id, container_id, data, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    source = db.query(Container).filter(Container.id == container_id).first()
    if not check_server_online(source.server_id):
        raise HTTPException(status_code=503, detail="源服务器 Agent 离线")
    target_server = db.query(Server).filter(Server.id == data.target_server_id).first()
    if not check_server_online(target_server.id):
        raise HTTPException(status_code=503, detail="目标服务器 Agent 离线")

    task_copy_container.delay(source.id, target.id)
    return target


@router.post("/{container_id}/migrate", response_model=dict)
async def migrate_container_endpoint(
    container_id: int,
    data: ContainerMigrateRequest,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        source, target = migrate_container(db, current_user.id, container_id, data, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not check_server_online(source.server_id):
        raise HTTPException(status_code=503, detail="源服务器 Agent 离线")
    if not check_server_online(data.target_server_id):
        raise HTTPException(status_code=503, detail="目标服务器 Agent 离线")

    task_migrate_container.delay(source.id, target.id)
    return {"detail": "容器迁移中", "source_id": source.id, "target_id": target.id}


@router.delete("/{container_id}", status_code=202)
async def delete_container_endpoint(
    container_id: int,
    request: Request,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None
    try:
        container = delete_container(db, container_id, current_user.id, client_ip)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if check_server_online(container.server_id):
        task_delete_container.delay(container.id)

    return {"detail": "容器删除中"}