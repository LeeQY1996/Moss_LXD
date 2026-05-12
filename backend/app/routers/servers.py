from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_approved_user
from app.models.user import User, UserRole
from app.models.server import Server
from app.models.container import ContainerStatus
from app.models.image_template import ImageTemplate
from app.schemas.server import ServerOut, ServerResourcesResponse, ContainerResourceInfo
from app.schemas.image_template import ImageTemplateOut
from app.services.resource_service import get_server_resources
from app.services.heartbeat_service import get_heartbeat_data, get_heartbeat_history, get_container_heartbeat_history

router = APIRouter()


@router.get("", response_model=list[ServerOut])
async def list_servers(
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.ADMIN:
        servers = db.query(Server).order_by(Server.id).all()
    else:
        accessible_ids = [s.id for s in current_user.accessible_servers]
        servers = db.query(Server).filter(Server.id.in_(accessible_ids)).order_by(Server.id).all()

    result = []
    for server in servers:
        server_out = ServerOut.model_validate(server)
        try:
            resources = get_server_resources(db, server.id)
            server_out.cpu_allocated = resources["cpu_allocated"]
            server_out.memory_allocated = resources["memory_allocated"]
            server_out.cpu_allocatable = resources["cpu_allocatable"]
            server_out.memory_allocatable = resources["memory_allocatable"]
            server_out.container_count = len(resources["containers"])
        except Exception:
            pass
        result.append(server_out)
    return result


@router.get("/{server_id}/resources", response_model=ServerResourcesResponse)
async def get_server_resources_endpoint(
    server_id: int,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.ADMIN:
        from app.models.user_server import user_servers
        link = db.query(user_servers).filter(
            user_servers.c.user_id == current_user.id,
            user_servers.c.server_id == server_id,
        ).first()
        if link is None:
            raise HTTPException(status_code=403, detail="您没有该服务器的访问权限")

    try:
        resources = get_server_resources(db, server_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    server = resources["server"]
    heartbeat_data = get_heartbeat_data(server_id)
    realtime = None
    heartbeat_containers = {}
    if heartbeat_data:
        realtime = {
            "cpu_usage_percent": heartbeat_data.get("cpu_usage_percent"),
            "memory_used_bytes": heartbeat_data.get("memory_used_bytes"),
            "load_average": heartbeat_data.get("load_average"),
        }
        for c in heartbeat_data.get("containers", []):
            heartbeat_containers[c["name"]] = c

    containers_out = []
    for c in resources["containers"]:
        c_info = ContainerResourceInfo(**c)
        hb = heartbeat_containers.get(c["container_name"])
        if hb:
            c_info.cpu_actual_usage_percent = hb.get("cpu_actual_usage_percent")
            c_info.memory_actual_usage_bytes = hb.get("memory_actual_usage_bytes")
        containers_out.append(c_info)

    return ServerResourcesResponse(
        server=ServerOut.model_validate(server),
        allocatable={"cpu": resources["cpu_allocatable"], "memory": resources["memory_allocatable"]},
        allocated={"cpu": resources["cpu_allocated"], "memory": resources["memory_allocated"]},
        available={"cpu": resources["cpu_available"], "memory": resources["memory_available"]},
        realtime=realtime,
        containers=containers_out,
    )


@router.get("/image-templates", response_model=list[ImageTemplateOut])
async def list_image_templates(
    server_id: int | None = None,
    current_user: User = Depends(require_approved_user),
    db: Session = Depends(get_db),
):
    query = db.query(ImageTemplate).filter(ImageTemplate.is_active == True)
    if server_id is not None:
        query = query.filter(ImageTemplate.servers.any(Server.id == server_id))
    templates = query.order_by(ImageTemplate.id).all()
    result = []
    for t in templates:
        out = ImageTemplateOut.model_validate(t)
        out.server_ids = [s.id for s in t.servers]
        result.append(out)
    return result


@router.get("/{server_id}/history")
async def get_server_history(
    server_id: int,
    minutes: int = Query(default=60, le=720),
    current_user: User = Depends(require_approved_user),
):
    if current_user.role != UserRole.ADMIN:
        from app.models.user_server import user_servers
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            link = db.query(user_servers).filter(
                user_servers.c.user_id == current_user.id,
                user_servers.c.server_id == server_id,
            ).first()
            if link is None:
                raise HTTPException(status_code=403, detail="您没有该服务器的访问权限")
        finally:
            db.close()
    return get_heartbeat_history(server_id, minutes)


@router.get("/{server_id}/container-history")
async def get_container_history(
    server_id: int,
    minutes: int = Query(default=60, le=720),
    current_user: User = Depends(require_approved_user),
):
    if current_user.role != UserRole.ADMIN:
        from app.models.user_server import user_servers
        from app.database import SessionLocal
        db = SessionLocal()
        try:
            link = db.query(user_servers).filter(
                user_servers.c.user_id == current_user.id,
                user_servers.c.server_id == server_id,
            ).first()
            if link is None:
                raise HTTPException(status_code=403, detail="您没有该服务器的访问权限")
        finally:
            db.close()
    return get_container_heartbeat_history(server_id, minutes)