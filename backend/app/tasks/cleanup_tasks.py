import logging
from datetime import datetime, timezone, timedelta

from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.server import Server, ServerStatus
from app.models.operation_log import OperationLog
from app.services.redis_pubsub import publish_event

from app.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.cleanup_tasks.check_heartbeat")
def check_heartbeat():
    db = SessionLocal()
    try:
        timeout_threshold = datetime.now(timezone.utc) - timedelta(seconds=settings.HEARTBEAT_TIMEOUT_SECONDS)
        offline_servers = db.query(Server).filter(
            Server.status == ServerStatus.ONLINE,
            Server.last_heartbeat < timeout_threshold,
        ).all()

        for server in offline_servers:
            logger.warning(f"Server {server.name} (id={server.id}) heartbeat timeout, marking as offline")
            server.status = ServerStatus.OFFLINE
            log = OperationLog(
                user_id=None,
                action="server_offline",
                target_type="server",
                target_id=server.id,
                detail={"reason": "heartbeat_timeout"},
            )
            db.add(log)
            publish_event("server:online_status", {"server_id": server.id, "status": "offline"})

        recovered_servers = db.query(Server).filter(
            Server.status == ServerStatus.OFFLINE,
            Server.last_heartbeat >= timeout_threshold,
        ).all()

        for server in recovered_servers:
            logger.info(f"Server {server.name} (id={server.id}) heartbeat recovered, marking as online")
            server.status = ServerStatus.ONLINE
            log = OperationLog(
                user_id=None,
                action="server_online",
                target_type="server",
                target_id=server.id,
                detail={"reason": "heartbeat_recovered"},
            )
            db.add(log)
            publish_event("server:online_status", {"server_id": server.id, "status": "online"})

        db.commit()
    except Exception as e:
        logger.error(f"Heartbeat check task failed: {e}")
        db.rollback()
    finally:
        db.close()