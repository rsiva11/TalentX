"""Retry policy for I/O-only tasks; business errors must not be retried.""" 
from celery import Task


class TransientRetryTask(Task):
    """Opt-in retry base for tasks that are safe to execute more than once.

    At-least-once delivery requires idempotency keys or atomic database guards.
    Avoid external side effects without an outbox / deduplication mechanism.
    """

    abstract = True
    autoretry_for = (ConnectionError, TimeoutError)
    retry_kwargs = {"max_retries": 3}
    retry_backoff = True
    retry_backoff_max = 60
    retry_jitter = True
