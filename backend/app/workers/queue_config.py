"""Central Celery queue definitions.
 
The existing worker subscribes to all configured queues. The notification
queue carries only tenant and message identifiers.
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
