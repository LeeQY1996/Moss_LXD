from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, servers, containers, admin, internal, websocket
from app.services.redis_pubsub import redis_pubsub
from app.config import settings

app = FastAPI(title="LXD Container Cluster Management", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
app.include_router(servers.router, prefix="/api/v1/servers", tags=["服务器"])
app.include_router(containers.router, prefix="/api/v1/containers", tags=["容器"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["管理员"])
app.include_router(internal.router, prefix="/api/v1/internal", tags=["内部接口"])
app.include_router(websocket.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.on_event("shutdown")
async def shutdown_event():
    redis_pubsub.stop()