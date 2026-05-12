import httpx

from app.config import settings


class AgentClient:
    def __init__(self, host: str, port: int, token: str):
        self.base_url = f"http://{host}:{port}"
        self.headers = {"X-Agent-Token": token}
        self.timeout = httpx.Timeout(
            connect=settings.AGENT_CONNECT_TIMEOUT,
            read=settings.AGENT_REQUEST_TIMEOUT,
            write=settings.AGENT_REQUEST_TIMEOUT,
            pool=settings.AGENT_REQUEST_TIMEOUT,
        )

    async def _request(self, method: str, path: str, json_data: dict | None = None) -> dict:
        try:
            async with httpx.AsyncClient(verify=False, timeout=self.timeout) as client:
                response = await client.request(
                    method,
                    f"{self.base_url}{path}",
                    headers=self.headers,
                    json=json_data,
                )
                response.raise_for_status()
                return response.json()
        except httpx.ConnectError:
            raise ConnectionError(f"无法连接到Agent: {self.base_url}")
        except httpx.TimeoutException:
            raise TimeoutError(f"Agent请求超时: {self.base_url}")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Agent返回错误: {e.response.status_code} {e.response.text}")

    async def create_container(self, name: str, image: str, user_ssh_port: int, user_jupyter_port: int, image_remote: str | None = None) -> dict:
        data: dict = {
            "name": name,
            "image": image,
            "user_ssh_port": user_ssh_port,
            "user_jupyter_port": user_jupyter_port,
        }
        if image_remote:
            data["image_remote"] = image_remote
        return await self._request("POST", "/agent/containers", data)

    async def start_container(self, name: str, cpu_limit: float, memory_limit: int, user_ssh_port: int | None = None, user_jupyter_port: int | None = None) -> dict:
        data: dict = {
            "cpu_limit": cpu_limit,
            "memory_limit": memory_limit,
        }
        if user_ssh_port:
            data["user_ssh_port"] = user_ssh_port
        if user_jupyter_port:
            data["user_jupyter_port"] = user_jupyter_port
        return await self._request("POST", f"/agent/containers/{name}/start", data)

    async def stop_container(self, name: str) -> dict:
        return await self._request("POST", f"/agent/containers/{name}/stop")

    async def switch_mode(self, name: str, mode: str, cpu_limit: float, memory_limit: int) -> dict:
        return await self._request("POST", f"/agent/containers/{name}/switch-mode", {
            "mode": mode,
            "cpu_limit": cpu_limit,
            "memory_limit": memory_limit,
        })

    async def delete_container(self, name: str, user_ssh_port: int, user_jupyter_port: int) -> dict:
        return await self._request("DELETE", f"/agent/containers/{name}", {
            "user_ssh_port": user_ssh_port,
            "user_jupyter_port": user_jupyter_port,
        })

    async def get_status(self) -> dict:
        return await self._request("GET", "/agent/status")

    async def get_images(self) -> list:
        return await self._request("GET", "/agent/images")

    async def prepare_transfer(self, name: str) -> dict:
        return await self._request("POST", f"/agent/containers/{name}/prepare-transfer", {})

    async def cleanup_transfer(self, name: str, transfer_id: str) -> dict:
        return await self._request("POST", f"/agent/containers/{name}/cleanup-transfer", {
            "transfer_id": transfer_id,
        })

    async def clone_from_remote(
        self,
        source_url: str,
        transfer_id: str,
        source_token: str,
        new_name: str,
        image_alias: str,
        user_ssh_port: int | None = None,
        user_jupyter_port: int | None = None,
    ) -> dict:
        data: dict = {
            "source_url": source_url,
            "transfer_id": transfer_id,
            "source_token": source_token,
            "new_name": new_name,
            "image_alias": image_alias,
        }
        if user_ssh_port:
            data["user_ssh_port"] = user_ssh_port
        if user_jupyter_port:
            data["user_jupyter_port"] = user_jupyter_port
        return await self._request("POST", "/agent/containers/clone-from-remote", data)

    async def init_container(self, name: str) -> dict:
        return await self._request("POST", f"/agent/containers/{name}/init", {})