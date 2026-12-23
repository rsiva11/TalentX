"""Authorization boundary for future application tasks.""" 
from app.workers.task_context import TaskContext


def require_task_authorization(context: TaskContext) -> None:
    """Fail closed until worker-side authorization is integrated.

    Do not use unverified caller-provided IDs as proof of access.
    Feature services must retrieve permissions from trusted persistence.
    """
    raise NotImplementedError(
        "Worker authorization must be implemented before protected tasks are enabled"
    )
