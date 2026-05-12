from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import agent_config


class AgentTokenMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/agent/"):
            token = request.headers.get("X-Agent-Token")
            if token != agent_config.agent_token:
                return Response(status_code=401, content="Invalid Agent Token")
        response = await call_next(request)
        return response