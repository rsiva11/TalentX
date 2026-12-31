"""Assign trusted request correlation IDs without accepting arbitrary client input."""
import logging
import time
from uuid import uuid4
from app.observability.guardrail_metrics import request_correlation

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger("talentx.requests")


class RequestIDMiddleware:
    """ASGI middleware that includes error responses and never logs credentials."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        correlation = uuid4()
        request_id = correlation.hex
        context_token = request_correlation.set(correlation)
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
            request_correlation.reset(context_token)
            elapsed_ms = (time.monotonic() - start) * 1000
            logger.info(
                "request_id=%s method=%s status=%d duration_ms=%.1f",
                request_id, scope.get("method", ""), status_code, elapsed_ms,
            )
