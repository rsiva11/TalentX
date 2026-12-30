"""Celery configuration for TalentX Redis broker and results backend.""" 
from celery import Celery

from app.core.config import get_settings
from app.workers.scheduler import BEAT_SCHEDULE
from app.workers.queue_config import DEFAULT_QUEUE, QUEUES, TASK_ROUTES

settings = get_settings()

celery_app = Celery(
    "talentx",
    broker=settings.celery_broker_url.get_secret_value(),
    backend=settings.celery_result_backend.get_secret_value(),
    include=["app.workers.tasks.system_tasks", "app.workers.tasks.email_tasks"],
)

celery_app.conf.update(
    beat_schedule=BEAT_SCHEDULE if settings.recruitment_email_enabled else {},
    task_default_queue=DEFAULT_QUEUE,
    task_default_routing_key=DEFAULT_QUEUE,
    task_queues=QUEUES,
    task_routes=TASK_ROUTES,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_ignore_result=False,
    task_track_started=True,
    result_expires=settings.celery_result_expires,
    task_soft_time_limit=max(1, settings.celery_task_timeout - 10),
    task_time_limit=settings.celery_task_timeout,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": max(3600, settings.celery_task_timeout * 3)},
    result_backend_transport_options={"visibility_timeout": max(3600, settings.celery_task_timeout * 3)},
    task_publish_retry=True,
    task_publish_retry_policy={"max_retries": 3, "interval_start": 0, "interval_step": 1, "interval_max": 3},
    timezone=settings.timezone,
    enable_utc=True,
)

__all__ = ["celery_app"]
