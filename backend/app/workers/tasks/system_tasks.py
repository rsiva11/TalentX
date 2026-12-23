"""Side-effect-free diagnostic task for verifying a running worker."""  
from datetime import datetime, timezone

from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.system_tasks.health_probe", ignore_result=False)
def health_probe() -> dict[str, str]:
    """Return a small JSON-serializable probe result; never accept sensitive data."""
    return {"status": "ok", "checked_at": datetime.now(timezone.utc).isoformat()}
