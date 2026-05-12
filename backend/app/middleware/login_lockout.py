from app.utils.redis_client import get_redis_client


LOCKOUT_MAX_ATTEMPTS = 5
LOCKOUT_WINDOW_SECONDS = 900  # 15 minutes
ADMIN_LOCKOUT_SECONDS = 900  # admin temporary lockout: 15 minutes


def is_login_locked(user_id: int) -> bool:
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    attempts = redis_client.get(key)
    return attempts is not None and int(attempts) >= LOCKOUT_MAX_ATTEMPTS


def is_admin_temp_locked(user_id: int) -> bool:
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    ttl = redis_client.ttl(key)
    attempts = redis_client.get(key)
    if attempts is None or ttl < 0:
        return False
    return int(attempts) >= LOCKOUT_MAX_ATTEMPTS


def get_admin_lockout_remaining(user_id: int) -> int | None:
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    ttl = redis_client.ttl(key)
    if ttl and ttl > 0:
        attempts = redis_client.get(key)
        if attempts and int(attempts) >= LOCKOUT_MAX_ATTEMPTS:
            return ttl
    return None


def get_remaining_attempts(user_id: int) -> int:
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    attempts = redis_client.get(key)
    if attempts is None:
        return LOCKOUT_MAX_ATTEMPTS
    current = int(attempts)
    if current >= LOCKOUT_MAX_ATTEMPTS:
        return 0
    return LOCKOUT_MAX_ATTEMPTS - current


def record_login_failure(user_id: int, is_admin: bool = False):
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    pipe = redis_client.pipeline()
    pipe.incr(key)
    if is_admin:
        pipe.expire(key, ADMIN_LOCKOUT_SECONDS)
    else:
        pipe.expire(key, LOCKOUT_WINDOW_SECONDS)
    pipe.execute()


def should_lock_account(user_id: int) -> bool:
    redis_client = get_redis_client()
    key = f"login_lockout:{user_id}"
    attempts = redis_client.get(key)
    return attempts is not None and int(attempts) >= LOCKOUT_MAX_ATTEMPTS


def clear_login_lockout(user_id: int):
    redis_client = get_redis_client()
    redis_client.delete(f"login_lockout:{user_id}")