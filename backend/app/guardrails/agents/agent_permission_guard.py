"""Registry authorization is bound to server-resolved scope, never model output."""
def require_registry_scope(request_scope: str, bound_scope: str | None) -> None:
    if bound_scope is not None and request_scope != bound_scope:
        raise PermissionError("Agent request tenant mismatch")
