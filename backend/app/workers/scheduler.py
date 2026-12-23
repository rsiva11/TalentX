"""Celery Beat schedule registry. 

No scheduled tasks are enabled by default; recruitment notifications and
retention jobs require policy and authorization review first.
"""
BEAT_SCHEDULE: dict[str, dict] = {}
