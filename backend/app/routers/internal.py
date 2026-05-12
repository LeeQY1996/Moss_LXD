import hmac
from fastapi import APIRouter, Depends, HTTPException, Request

from app.database import get_db
from app.schemas.heartbeat import HeartbeatRequest
from app.services.heartbeat_service import process_heartbeat
from app.models.container import Container, ContainerStatus
from app.models.server import Server
from app.models.user import User

router = APIRouter()


def _verify_agent_token(request: Request, db, server_id: int) -> Server:
    agent_token = request.headers.get("X-Agent-Token")
    if not agent_token:
        raise HTTPException(status_code=401, detail="缺少 Agent Token")
    server = db.query(Server).filter(Server.id == server_id).first()
    if server is None:
        raise HTTPException(status_code=404, detail="服务器不存在")
    if not hmac.compare_digest(server.agent_token, agent_token):
        raise HTTPException(status_code=401, detail="Agent Token 无效")
    return server


@router.post("/heartbeat")
async def receive_heartbeat(
    data: HeartbeatRequest,
    request: Request,
    db=Depends(get_db),
):
    _verify_agent_token(request, db, data.server_id)
    process_heartbeat(db, data.model_dump())
    return {"status": "ok"}


@router.get("/agent-containers")
async def get_agent_containers(
    server_id: int,
    request: Request,
    db=Depends(get_db),
):
    _verify_agent_token(request, db, server_id)

    containers = db.query(Container).filter(
        Container.server_id == server_id,
        Container.status != ContainerStatus.DELETING,
    ).all()

    result = []
    for c in containers:
        user = db.query(User).filter(User.id == c.user_id).first()
        result.append({
            "id": c.id,
            "container_name": c.container_name,
            "status": c.status.value,
            "image": c.image,
            "user_ssh_port": user.port_ssh if user else None,
            "user_jupyter_port": user.port_jupyter if user else None,
        })

    return result