import psutil
from fastapi import APIRouter

from app.services.lxd_service import LXDService

router = APIRouter()


@router.get("/status")
async def get_status():
    lxd = LXDService()
    containers = lxd.list_containers()

    return {
        "server_id": None,
        "status": "online",
        "cpu_total": psutil.cpu_count(),
        "memory_total": psutil.virtual_memory().total,
        "containers": containers,
    }