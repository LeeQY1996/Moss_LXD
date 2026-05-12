from celery import Celery

from app.config import settings

celery_app = Celery(
    "lxd_manager",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "check-heartbeat": {
            "task": "app.tasks.cleanup_tasks.check_heartbeat",
            "schedule": 30.0,
        },
    },
)

celery_app.conf.update(
    include=["app.tasks.container_tasks", "app.tasks.cleanup_tasks"],
)