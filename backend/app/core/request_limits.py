import asyncio

from starlette.responses import JSONResponse

from app.schemas.project import ErrorResponse

MAX_BODY = 2 * 1024 * 1024


def error(status, code, message):
    return JSONResponse(
        ErrorResponse(
            code=code, message=message, retryable=status >= 500, details=None
        ).model_dump(),
        status_code=status,
    )


class RequestLimits:
    """Limit both chunked and fixed-size requests before JSON parsing."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body = bytearray()
        try:
            async with asyncio.timeout(20):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > MAX_BODY:
                        return await error(
                            413,
                            "body_limit",
                            "Project exceeds 2 MiB. Copy your draft before starting a new project.",
                        )(scope, receive, send)
                    body.extend(chunk)
                    if not message.get("more_body"):
                        break
        except TimeoutError:
            return await error(
                408, "upload_timeout", "Upload timed out. Please retry."
            )(scope, receive, send)

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
