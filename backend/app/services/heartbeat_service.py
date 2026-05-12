import json
from datetime import datetime, timezone, timedelta

from app.utils.redis_client import get_redis_client
from app.models.server import Server, ServerStatus
from app.models.operation_log import OperationLog
from app.services.redis_pubsub import publish_event


from app.config import settings

def _store_heartbeat_history(server_id: int, data: dict) -> None:
    redis_client = get_redis_client()
    key = f"heartbeat_history:{server_id}"
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "cpu_usage_percent": data.get("cpu_usage_percent"),
        "memory_used_bytes": data.get("memory_used_bytes"),
        "load_average": data.get("load_average"),
    }
    redis_client.lpush(key, json.dumps(entry))
    redis_client.ltrim(key, 0, 719)
    redis_client.expire(key, 86400)

    containers = data.get("containers", [])
    if containers:
        ckey = f"container_heartbeat_history:{server_id}"
        centry = {
            "timestamp": entry["timestamp"],
            "containers": [
                {
                    "name": c.get("name"),
                    "cpu_actual_usage_percent": c.get("cpu_actual_usage_percent"),
                    "memory_actual_usage_bytes": c.get("memory_actual_usage_bytes"),
                }
                for c in containers
            ],
        }
        redis_client.lpush(ckey, json.dumps(centry))
        redis_client.ltrim(ckey, 0, 719)
        redis_client.expire(ckey, 86400)


def process_heartbeat(db, data: dict) -> None:
    redis_client = get_redis_client()
    server_id = data["server_id"]

    redis_client.setex(
        f"heartbeat:{server_id}",
        settings.HEARTBEAT_TIMEOUT_SECONDS,
        json.dumps(data),
    )

    _store_heartbeat_history(server_id, data)

    server = db.query(Server).filter(Server.id == server_id).first()
    if server:
        was_offline = server.status == ServerStatus.OFFLINE
        server.last_heartbeat = datetime.now(timezone.utc)
        if was_offline:
            server.status = ServerStatus.ONLINE
            db.commit()
            publish_event("server:online_status", {"server_id": server_id, "status": "online"})
        else:
            db.commit()

    publish_event("server:heartbeat", {
        "server_id": server_id,
        "realtime": {
            "cpu_usage_percent": data.get("cpu_usage_percent"),
            "memory_used_bytes": data.get("memory_used_bytes"),
            "load_average": data.get("load_average"),
        },
        "allocated": {
            "cpu": data.get("cpu_total", 0) - (server.cpu_reserve if server else 0),
            "memory": data.get("memory_total", 0) - (server.memory_reserve if server else 0),
        }
    })

    cpu_usage = data.get("cpu_usage_percent", 0)
    memory_total = data.get("memory_total", 0)
    memory_used = data.get("memory_used_bytes", 0)
    load_average = data.get("load_average", [0, 0, 0])

    if memory_total > 0 and memory_used / memory_total > 0.95:
        log = OperationLog(
            user_id=None,
            action="resource_alert",
            target_type="server",
            target_id=server_id,
            detail={"alert": "memory_high", "usage_percent": round(memory_used / memory_total * 100, 2)},
        )
        db.add(log)
        db.commit()

    if load_average and load_average[0] is not None and server is not None and load_average[0] > server.cpu_total * 2:
        log = OperationLog(
            user_id=None,
            action="resource_alert",
            target_type="server",
            target_id=server_id,
            detail={"alert": "cpu_high", "load_1min": load_average[0]},
        )
        db.add(log)
        db.commit()


def get_heartbeat_data(server_id: int) -> dict | None:
    redis_client = get_redis_client()
    data = redis_client.get(f"heartbeat:{server_id}")
    if data:
        return json.loads(data)
    return None


def check_server_online(server_id: int) -> bool:
    redis_client = get_redis_client()
    return redis_client.exists(f"heartbeat:{server_id}") > 0


def get_heartbeat_history(server_id: int, minutes: int = 60) -> list[dict]:
    redis_client = get_redis_client()
    key = f"heartbeat_history:{server_id}"
    raw_entries = redis_client.lrange(key, 0, -1)
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    result = []
    for entry in reversed(raw_entries):
        try:
            d = json.loads(entry)
            ts = datetime.fromisoformat(d["timestamp"])
            if ts >= cutoff:
                result.append(d)
        except (json.JSONDecodeError, KeyError, ValueError):
            continue
    return result


def get_container_heartbeat_history(server_id: int, minutes: int = 60) -> list[dict]:
    redis_client = get_redis_client()
    key = f"container_heartbeat_history:{server_id}"
    raw_entries = redis_client.lrange(key, 0, -1)
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    result = []
    for entry in reversed(raw_entries):
        try:
            d = json.loads(entry)
            ts = datetime.fromisoformat(d["timestamp"])
            if ts >= cutoff:
                result.append(d)
        except (json.JSONDecodeError, KeyError, ValueError):
            continue
    return result