from fastapi import Request, HTTPException, status

from app.utils.redis_client import get_redis_client


async def check_rate_limit(request: Request, key_prefix: str, max_requests: int, window_seconds: int):
    redis_client = get_redis_client()
    client_ip = request.client.host if request.client else "unknown"
    key = f"rate_limit:{key_prefix}:{client_ip}"
    current = redis_client.incr(key)
    if current == 1:
        redis_client.expire(key, window_seconds)
    if current > max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="请求过于频繁，请稍后再试",
        )