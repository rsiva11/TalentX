"""Assign trusted request correlation IDs without accepting arbitrary client input."""
import logging
import re 
import time
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("talentx.requests")
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class RequestIDMiddleware:
    """ASGI middleware that includes error responses and never logs credentials."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers", []))
        # Incoming IDs are untrusted: accept only a short safe value.
        proposed = headers.get(b"x-request-id", b"").decode("ascii", errors="ignore")
        request_id = proposed if _SAFE_ID.fullmatch(proposed) else uuid4().hex
        scope.setdefault("state", {})["request_id"] = request_id
        start = time.monotonic()
        status_code = 500

        async def send_with_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                response_headers = MutableHeaders(scope=message)
                response_headers["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            elapsed_ms = (time.monotonic() - start) * 1000
            logger.info(
                "request_id=%s method=%s status=%d duration_ms=%.1f",
                request_id, scope.get("method", ""), status_code, elapsed_ms,
            )
