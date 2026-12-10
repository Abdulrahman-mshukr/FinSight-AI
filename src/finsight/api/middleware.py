"""Request correlation and bounded request-body middleware."""
import json
import uuid
from starlette.types import ASGIApp, Receive, Scope, Send


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, max_request_bytes: int) -> None:
        self.app = app
        self.max_request_bytes = max_request_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode("latin1").lower(): v.decode("latin1") for k, v in scope.get("headers", [])}
        supplied_id = headers.get("x-request-id", "")
        try:
            request_id = str(uuid.UUID(supplied_id))
        except (ValueError, TypeError, AttributeError):
            request_id = str(uuid.uuid4())

        state = scope.setdefault("state", {})
        state["request_id"] = request_id

        raw_length = headers.get("content-length")
        if raw_length:
            try:
                content_length = int(raw_length)
            except ValueError:
                content_length = self.max_request_bytes + 1
            if content_length > self.max_request_bytes:
                body = json.dumps({
                    "request_id": request_id,
                    "error": {
                        "code": "REQUEST_TOO_LARGE",
                        "message": "The request body exceeds the configured size limit.",
                        "details": {"max_bytes": self.max_request_bytes},
                    },
                }).encode("utf-8")
                await send({
                    "type": "http.response.start",
                    "status": 413,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                        (b"x-request-id", request_id.encode("ascii")),
                    ],
                })
                await send({"type": "http.response.body", "body": body})
                return

        async def send_with_request_id(message):
            if message["type"] == "http.response.start":
                response_headers = list(message.get("headers", []))
                response_headers.append((b"x-request-id", request_id.encode("ascii")))
                message = {**message, "headers": response_headers}
            await send(message)

        await self.app(scope, receive, send_with_request_id)
