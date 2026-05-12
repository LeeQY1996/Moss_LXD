from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.container import Container, ContainerStatus
from app.models.server import Server
from app.models.user import User


def get_server_resources(db: Session, server_id: int) -> dict:
    server = db.query(Server).filter(Server.id == server_id).first()
    if server is None:
        raise ValueError("服务器不存在")

    cpu_allocatable = server.cpu_total - server.cpu_reserve
    memory_allocatable = server.memory_total - server.memory_reserve

    running_containers = db.query(Container).filter(
        Container.server_id == server_id,
        Container.status == ContainerStatus.RUNNING,
    ).all()

    cpu_allocated = sum(c.cpu_limit for c in running_containers)
    memory_allocated = sum(c.memory_limit for c in running_containers)

    cpu_available = cpu_allocatable - cpu_allocated
    memory_available = memory_allocatable - memory_allocated

    user_ids = list(set(c.user_id for c in running_containers))
    users_map = {}
    if user_ids:
        users = db.query(User).filter(User.id.in_(user_ids)).all()
        users_map = {u.id: u.username for u in users}

    container_infos = [
        {
            "id": c.id,
            "container_name": c.container_name,
            "username": users_map.get(c.user_id, "unknown"),
            "status": c.status.value,
            "mode": c.mode.value,
            "cpu_limit": c.cpu_limit,
            "memory_limit": c.memory_limit,
        }
        for c in running_containers
    ]

    return {
        "server": server,
        "cpu_allocatable": cpu_allocatable,
        "memory_allocatable": memory_allocatable,
        "cpu_allocated": cpu_allocated,
        "memory_allocated": memory_allocated,
        "cpu_available": cpu_available,
        "memory_available": memory_available,
        "containers": container_infos,
    }