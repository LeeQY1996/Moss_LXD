import asyncio
import logging
import uvicorn
from fastapi import FastAPI

logging.basicConfig(level=logging.INFO)

from app.routers import containers, status
from app.middleware.auth import AgentTokenMiddleware
from app.services.heartbeat import start_heartbeat_thread

app = FastAPI(title="LXD Agent", version="1.0.0")

app.add_middleware(AgentTokenMiddleware)

app.include_router(containers.router, prefix="/agent", tags=["容器操作"])
app.include_router(status.router, prefix="/agent", tags=["Agent状态"])


@app.on_event("startup")
async def startup_event():
    from app.services.iptables_service import IptablesService
    iptables = IptablesService()
    await asyncio.to_thread(iptables.rebuild_all)
    start_heartbeat_thread()
    logging.info("Agent started")


if __name__ == "__main__":
    from app.config import agent_config
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=agent_config.agent_port,
        log_level="info",
    )