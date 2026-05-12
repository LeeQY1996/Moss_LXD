import threading
import time
import logging
import psutil

import requests

from app.config import agent_config
from app.services.lxd_service import LXDService

logger = logging.getLogger(__name__)

_heartbeat_thread = None


def collect_system_metrics() -> dict:
    cpu_count = psutil.cpu_count()
    memory = psutil.virtual_memory()
    load_avg = psutil.getloadavg() if hasattr(psutil, "getloadavg") else (0, 0, 0)

    return {
        "cpu_total": float(cpu_count),
        "memory_total": memory.total,
        "cpu_usage_percent": psutil.cpu_percent(interval=1),
        "memory_used_bytes": memory.used,
        "load_average": list(load_avg),
    }


def collect_container_metrics() -> list:
    lxd = LXDService()
    try:
        return lxd.list_containers()
    except Exception as e:
        logger.error(f"Failed to collect container metrics: {e}")
        return []


def send_heartbeat():
    while True:
        try:
            system_metrics = collect_system_metrics()
            container_metrics = collect_container_metrics()

            payload = {
                "server_id": agent_config.server_id,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "cpu_total": system_metrics["cpu_total"],
                "memory_total": system_metrics["memory_total"],
                "cpu_usage_percent": system_metrics["cpu_usage_percent"],
                "memory_used_bytes": system_metrics["memory_used_bytes"],
                "load_average": system_metrics["load_average"],
                "containers": container_metrics,
            }

            url = f"{agent_config.central_server_url}/api/v1/internal/heartbeat"
            headers = {"X-Agent-Token": agent_config.agent_token}
            response = requests.post(url, json=payload, headers=headers, timeout=10, verify=False)

            if response.status_code != 200:
                logger.warning(f"Heartbeat failed: {response.status_code}")

        except Exception as e:
            logger.error(f"Heartbeat send error: {e}")

        time.sleep(agent_config.heartbeat_interval)


def start_heartbeat_thread():
    global _heartbeat_thread
    if _heartbeat_thread is None or not _heartbeat_thread.is_alive():
        _heartbeat_thread = threading.Thread(target=send_heartbeat, daemon=True)
        _heartbeat_thread.start()
        logger.info("Heartbeat thread started")