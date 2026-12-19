"""Verify Celery configuration or dispatch one safe worker probe."""
import argparse

from app.workers.celery_app import celery_app
from app.workers.queue_config import DEFAULT_QUEUE


def main(dispatch: bool, timeout: int) -> None:
    if not celery_app.conf.accept_content == ["json"]:
        raise RuntimeError("Celery must accept JSON only")
    if celery_app.conf.task_default_queue != DEFAULT_QUEUE:
        raise RuntimeError("Unexpected default queue")
    print(f"Celery configured: queue={DEFAULT_QUEUE}, serialization=json")
    if dispatch:
        result = celery_app.send_task("app.workers.tasks.system_tasks.health_probe")
        print(f"Task submitted: {result.id}")
        print(f"Task result: {result.get(timeout=timeout, propagate=True)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", action="store_true", help="Submit probe to a running worker")
    parser.add_argument("--timeout", type=int, default=20)
    args = parser.parse_args()
    if args.timeout < 1 or args.timeout > 120:
        parser.error("--timeout must be from 1 to 120 seconds")
    main(args.dispatch, args.timeout)
