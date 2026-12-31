"""Reject detectable personal identifiers in general model responses."""
from app.inference.contracts import InvalidModelOutput
from app.security.pii_protection import contains_pii


def require_minimized_output(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, str) and contains_pii(item):
            raise InvalidModelOutput("Model output contains sensitive identifiers")
        if isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
