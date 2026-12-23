"""Dead-letter integration placeholder (fail closed, not silently discarded).""" 


def route_failed_task(*_args, **_kwargs) -> None:
    """Configure a durable, audited dead-letter store before using this hook."""
    raise NotImplementedError("Durable dead-letter handling is not configured")
