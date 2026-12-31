"""One invocation per child process, bound to exact validated arguments.

The local OS/service account remains the trust boundary. This is not an
authentication mechanism against arbitrary code running with backend secrets.
"""
import hashlib
import hmac
import json
import os
import time
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

from app.guardrails.tools.tool_permission_guard import ToolOrigin, require_tool_permission

PERMIT_ENV = "TALENTX_MCP_INVOCATION_PERMIT"


def _signature(settings, origin, name, arguments, expiry):
    message = json.dumps([origin.value, name, arguments, expiry],
                         sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    key = settings.jwt_secret_key.get_secret_value().encode("utf-8")
    return hmac.new(key, b"talentx-mcp-permit-v1\0" + message.encode("utf-8"),
                    hashlib.sha256).hexdigest()


def issue_permit(settings, origin, name, arguments, timeout):
    require_tool_permission(origin, name)
    expiry = int(time.time()) + timeout
    return f"{origin.value}:{expiry}:{_signature(settings, origin, name, arguments, expiry)}"


def consume_permit(settings, name, arguments):
    # Consume before any await, even if the presented permit is invalid.
    raw = os.environ.pop(PERMIT_ENV, "")
    try:
        origin_text, expiry_text, signature = raw.split(":")
        origin = ToolOrigin(origin_text)
        expiry = int(expiry_text)
        require_tool_permission(origin, name)
        if not time.time() <= expiry <= time.time() + 120:
            raise ValueError()
        if not hmac.compare_digest(signature, _signature(settings, origin, name, arguments, expiry)):
            raise ValueError()
    except (ValueError, TypeError, PermissionError):
        record_security_event(SecurityEvent.TOOL_PERMIT_REJECTED)
        raise PermissionError("MCP_INVOCATION_NOT_AUTHORIZED") from None
