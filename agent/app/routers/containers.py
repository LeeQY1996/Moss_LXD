import logging
import os
import time
import hmac
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from app.services.lxd_service import LXDService
from app.services.iptables_service import IptablesService
from app.config import agent_config

logger = logging.getLogger(__name__)

from pydantic import BaseModel


class DeleteRequest(BaseModel):
    user_ssh_port: int | None = None
    user_jupyter_port: int | None = None


class CreateRequest(BaseModel):
    name: str
    image: str | None = None
    user_ssh_port: int | None = None
    user_jupyter_port: int | None = None
    image_remote: str | None = None


class StartRequest(BaseModel):
    cpu_limit: float | None = None
    memory_limit: int | None = None
    user_ssh_port: int | None = None
    user_jupyter_port: int | None = None


class SwitchModeRequest(BaseModel):
    mode: str | None = None
    cpu_limit: float | None = None
    memory_limit: int | None = None


class PrepareTransferRequest(BaseModel):
    pass


class CleanupTransferRequest(BaseModel):
    transfer_id: str


class CloneFromRemoteRequest(BaseModel):
    source_url: str
    transfer_id: str
    source_token: str
    new_name: str
    image_alias: str
    user_ssh_port: int | None = None
    user_jupyter_port: int | None = None


class InitContainerRequest(BaseModel):
    pass


_transfer_store: dict[str, dict] = {}

router = APIRouter()


@router.post("/containers")
async def create_container(data: CreateRequest):
    name = data.name
    image = data.image
    user_ssh_port = data.user_ssh_port
    user_jupyter_port = data.user_jupyter_port
    host_ip = agent_config.host_ip

    if not name:
        raise HTTPException(status_code=400, detail="缺少容器名称")

    lxd = LXDService()
    iptables = IptablesService()

    if lxd.container_exists(name):
        logger.info(f"Container {name} already exists, adopting it")
        state = lxd._get_container_state(name)
        was_running = state == "Running"

        if not was_running:
            logger.info(f"Starting stopped container {name} briefly to set up iptables")
            lxd.start_container(name)
            time.sleep(3)

        container_ip = lxd.wait_for_ip(name)
        if container_ip:
            if user_ssh_port:
                iptables.add_forward(user_ssh_port, container_ip, 22, host_ip)
            if user_jupyter_port:
                iptables.add_forward(user_jupyter_port, container_ip, 8888, host_ip)

        lxd.init_container(name)

        if not was_running:
            logger.info(f"Stopping container {name} (restoring original stopped state)")
            lxd.stop_container(name)

        return {"status": "adopted", "name": name, "ip": container_ip}

    username = name.rsplit("-", 1)[0] if "-" in name else name
    if username != name and lxd.container_exists(username):
        logger.info(f"Found container with old name {username}, renaming to {name}")
        state = lxd._get_container_state(username)
        was_running = state == "Running"

        lxd.rename_container(username, name)

        if not was_running:
            logger.info(f"Starting renamed container {name} briefly to set up iptables")
            lxd.start_container(name)
            time.sleep(3)

        container_ip = lxd.wait_for_ip(name)
        if container_ip:
            if user_ssh_port:
                iptables.add_forward(user_ssh_port, container_ip, 22, host_ip)
            if user_jupyter_port:
                iptables.add_forward(user_jupyter_port, container_ip, 8888, host_ip)

        lxd.init_container(name)

        if not was_running:
            logger.info(f"Stopping container {name} (restoring stopped state)")
            lxd.stop_container(name)

        return {"status": "adopted", "name": name, "ip": container_ip}

    if not image:
        raise HTTPException(status_code=400, detail="新建容器需要指定镜像")

    image_remote = data.image_remote
    if image_remote and ':' not in image:
        full_image = f"{image_remote}:{image}"
    else:
        full_image = image

    try:
        result = lxd.create_container(name, full_image)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建容器失败: {str(e)}")

    container_ip = lxd.wait_for_ip(name)
    if container_ip:
        if user_ssh_port:
            iptables.add_forward(user_ssh_port, container_ip, 22, host_ip)
        if user_jupyter_port:
            iptables.add_forward(user_jupyter_port, container_ip, 8888, host_ip)

    lxd.init_container(name)

    logger.info(f"Stopping newly created container {name}")
    lxd.stop_container(name)

    return {"status": "created", "name": name, "ip": container_ip}


@router.post("/containers/{name}/start")
async def start_container(name: str, data: StartRequest):
    cpu_limit = data.cpu_limit
    memory_limit = data.memory_limit
    user_ssh_port = data.user_ssh_port
    user_jupyter_port = data.user_jupyter_port
    host_ip = agent_config.host_ip

    lxd = LXDService()
    iptables = IptablesService()

    if cpu_limit:
        lxd.set_cpu_limit(name, cpu_limit)
    if memory_limit:
        lxd.set_memory_limit(name, memory_limit)

    try:
        lxd.start_container(name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"启动容器失败: {str(e)}")

    if user_ssh_port or user_jupyter_port:
        container_ip = lxd.wait_for_ip(name)
        if container_ip:
            if user_ssh_port:
                iptables.add_forward(user_ssh_port, container_ip, 22, host_ip)
            if user_jupyter_port:
                iptables.add_forward(user_jupyter_port, container_ip, 8888, host_ip)

    return {"status": "started", "name": name}


@router.post("/containers/{name}/stop")
async def stop_container(name: str):
    lxd = LXDService()

    try:
        lxd.stop_container(name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停止容器失败: {str(e)}")

    return {"status": "stopped", "name": name}


@router.post("/containers/{name}/switch-mode")
async def switch_container_mode(name: str, data: SwitchModeRequest):
    mode = data.mode
    cpu_limit = data.cpu_limit
    memory_limit = data.memory_limit

    lxd = LXDService()

    if cpu_limit:
        lxd.set_cpu_limit(name, cpu_limit)
    if memory_limit:
        lxd.set_memory_limit(name, memory_limit)

    return {"status": "mode_switched", "name": name, "mode": mode}


@router.delete("/containers/{name}")
async def delete_container(name: str, data: DeleteRequest | None = None):
    lxd = LXDService()
    iptables = IptablesService()
    host_ip = agent_config.host_ip

    container_ip = lxd.get_container_ip(name)

    try:
        lxd.delete_container(name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除容器失败: {str(e)}")

    if data and (data.user_ssh_port or data.user_jupyter_port):
        user_ssh_port = data.user_ssh_port
        user_jupyter_port = data.user_jupyter_port

        if container_ip:
            if user_ssh_port:
                iptables.remove_forward(user_ssh_port, container_ip, 22, host_ip)
            if user_jupyter_port:
                iptables.remove_forward(user_jupyter_port, container_ip, 8888, host_ip)
        else:
            if user_ssh_port:
                iptables.remove_forward_by_host_port(user_ssh_port, host_ip)
            if user_jupyter_port:
                iptables.remove_forward_by_host_port(user_jupyter_port, host_ip)

    return {"status": "deleted", "name": name}


@router.post("/containers/{name}/prepare-transfer")
async def prepare_transfer(name: str):
    lxd = LXDService()
    transfer_id = f"migrate-{uuid4().hex[:12]}"
    snapshot_name = f"snap-{transfer_id}"
    image_alias = f"img-{transfer_id}"

    if not lxd.container_exists(name):
        raise HTTPException(status_code=404, detail=f"容器 {name} 不存在")

    try:
        lxd.snapshot_container(name, snapshot_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建快照失败: {str(e)}")

    try:
        lxd.publish_snapshot(name, snapshot_name, image_alias)
    except Exception as e:
        try:
            lxd.delete_snapshot(name, snapshot_name)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"发布镜像失败: {str(e)}")

    filepath = f"/tmp/{image_alias}.tar"
    try:
        lxd.export_image(image_alias, filepath)
    except Exception as e:
        try:
            lxd.delete_image(image_alias)
            lxd.delete_snapshot(name, snapshot_name)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"导出镜像失败: {str(e)}")

    try:
        lxd.delete_image(image_alias)
    except Exception:
        pass

    try:
        lxd.delete_snapshot(name, snapshot_name)
    except Exception:
        pass

    file_size = os.path.getsize(filepath) if os.path.exists(filepath) else 0

    _transfer_store[transfer_id] = {
        "filepath": filepath,
        "container_name": name,
        "created_at": time.time(),
        "file_size": file_size,
    }

    logger.info(f"Prepared transfer {transfer_id}: image exported to {filepath} ({file_size} bytes)")

    return {
        "transfer_id": transfer_id,
        "image_alias": image_alias,
        "file_size": file_size,
    }


@router.post("/containers/{name}/cleanup-transfer")
async def cleanup_transfer(name: str, data: CleanupTransferRequest):
    transfer_id = data.transfer_id
    info = _transfer_store.pop(transfer_id, None)

    if info:
        filepath = info.get("filepath")
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
            logger.info(f"Cleaned up transfer file: {filepath}")

    return {"status": "cleaned"}


@router.get("/transfer/download/{transfer_id}")
async def download_transfer(transfer_id: str, request: Request):
    token = request.headers.get("X-Agent-Token")
    if not token or not hmac.compare_digest(token, agent_config.agent_token):
        raise HTTPException(status_code=401, detail="Invalid Agent Token")

    info = _transfer_store.get(transfer_id)
    if not info:
        raise HTTPException(status_code=404, detail="Transfer not found")

    filepath = info["filepath"]
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")

    file_size = os.path.getsize(filepath)

    def iterfile():
        with open(filepath, "rb") as f:
            while chunk := f.read(65536):
                yield chunk

    return StreamingResponse(
        iterfile(),
        media_type="application/x-tar",
        headers={"Content-Length": str(file_size)},
    )


@router.post("/containers/clone-from-remote")
async def clone_from_remote(data: CloneFromRemoteRequest):
    source_url = data.source_url
    transfer_id = data.transfer_id
    source_token = data.source_token
    new_name = data.new_name
    image_alias = data.image_alias
    user_ssh_port = data.user_ssh_port
    user_jupyter_port = data.user_jupyter_port
    host_ip = agent_config.host_ip

    import httpx
    lxd = LXDService()
    iptables = IptablesService()

    download_url = f"{source_url}/agent/transfer/download/{transfer_id}"
    tmp_file = f"/tmp/{image_alias}.tar"

    try:
        logger.info(f"Downloading image from {download_url}")
        async with httpx.AsyncClient(timeout=httpx.Timeout(300)) as client:
            async with client.stream("GET", download_url, headers={"X-Agent-Token": source_token}) as resp:
                resp.raise_for_status()
                with open(tmp_file, "wb") as f:
                    async for chunk in resp.aiter_bytes(65536):
                        f.write(chunk)
        logger.info(f"Downloaded image to {tmp_file}")
    except Exception as e:
        if os.path.exists(tmp_file):
            os.remove(tmp_file)
        raise HTTPException(status_code=500, detail=f"下载镜像失败: {str(e)}")

    try:
        lxd.import_image(tmp_file, image_alias)
        logger.info(f"Imported image {image_alias}")
    except Exception as e:
        if os.path.exists(tmp_file):
            os.remove(tmp_file)
        raise HTTPException(status_code=500, detail=f"导入镜像失败: {str(e)}")

    try:
        if os.path.exists(tmp_file):
            os.remove(tmp_file)
    except Exception:
        pass

    try:
        lxd.launch_from_image_alias(new_name, image_alias)
        logger.info(f"Launched container {new_name} from image {image_alias}")
    except Exception as e:
        try:
            lxd.delete_image(image_alias)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"创建容器失败: {str(e)}")

    try:
        lxd.delete_image(image_alias)
    except Exception:
        pass

    container_ip = lxd.wait_for_ip(new_name)
    if container_ip:
        if user_ssh_port:
            iptables.add_forward(user_ssh_port, container_ip, 22, host_ip)
        if user_jupyter_port:
            iptables.add_forward(user_jupyter_port, container_ip, 8888, host_ip)

    lxd.init_container(new_name)

    lxd.stop_container(new_name)
    logger.info(f"Cloned container {new_name} from remote, ip={container_ip}")

    return {"status": "cloned", "name": new_name, "ip": container_ip}


@router.post("/containers/{name}/init")
async def init_container(name: str):
    lxd = LXDService()

    try:
        lxd.init_container(name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"初始化容器失败: {str(e)}")

    return {"status": "initialized", "name": name}


@router.get("/images")
async def list_images():
    lxd = LXDService()
    images = lxd.list_images()
    return images