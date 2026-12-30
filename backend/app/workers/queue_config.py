"""Central Celery queue definitions.
 
The single baseline queue is deliberately consumed by the existing worker
command without additional -Q flags. Add dedicated queues with matching
worker deployments when domain workflows are implemented.
"""
from kombu import Queue

DEFAULT_QUEUE = "talentx"

EMAIL_QUEUE = "talentx.notifications"
QUEUES = (Queue(DEFAULT_QUEUE, routing_key=DEFAULT_QUEUE), Queue(EMAIL_QUEUE, routing_key=EMAIL_QUEUE))

TASK_ROUTES = {
    "app.workers.tasks.email_tasks.*": {"queue": EMAIL_QUEUE, "routing_key": EMAIL_QUEUE},
    "app.workers.tasks.system_tasks.health_probe": {
        "queue": DEFAULT_QUEUE,
        "routing_key": DEFAULT_QUEUE,
    },
}
