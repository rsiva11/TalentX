"""Durable MongoDB outbox reconciliation, triggered by a single Celery Beat."""
BEAT_SCHEDULE = {
    "recruitment-email-sweep": {
        "task": "app.workers.tasks.email_tasks.sweep",
        "schedule": 20.0,
        "options": {"expires": 30},
    },
}
