"""Bearer-token protection for the PipelineGuard MCP HTTP transport."""

import hmac
import os
from collections.abc import Awaitable, Callable
from typing import Any

MIN_BEARER_TOKEN_LENGTH = 32


def verify_bearer_token(
    authorization_header: str | None,
    expected_token: str | None,
) -> bool:
    """Verify an HTTP bearer token without comparing secrets in plain time."""
    if (
        not isinstance(expected_token, str)
        or len(expected_token) < MIN_BEARER_TOKEN_LENGTH
        or not isinstance(authorization_header, str)
    ):
        return False

    scheme, separator, supplied_token = authorization_header.partition(" ")
    if scheme.lower() != "bearer" or not separator or not supplied_token:
        return False
    return hmac.compare_digest(supplied_token, expected_token)


class BearerTokenMiddleware:
    """Require a configured bearer token before forwarding MCP HTTP requests."""

    def __init__(
        self,
        app: Callable[..., Awaitable[None]],
        expected_token: str | None = None,
    ) -> None:
        self.app = app
        self.expected_token = expected_token

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[..., Awaitable[Any]],
        send: Callable[..., Awaitable[None]],
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        configured_token = (
            self.expected_token
            if self.expected_token is not None
            else os.getenv("MCP_BEARER_TOKEN")
        )
        if not isinstance(configured_token, str) or len(configured_token) < MIN_BEARER_TOKEN_LENGTH:
            await self._respond(
                send,
                status=503,
                message="MCP bearer authentication is not configured.",
            )
            return

        authorization_header = next(
            (
                value.decode("latin-1")
                for key, value in scope.get("headers", [])
                if key.lower() == b"authorization"
            ),
            None,
        )
        if not verify_bearer_token(
            authorization_header,
            configured_token,
        ):
            await self._respond(
                send,
                status=401,
                message="A valid bearer token is required.",
                authenticate=True,
            )
            return

        await self.app(scope, receive, send)

    @staticmethod
    async def _respond(
        send: Callable[..., Awaitable[None]],
        status: int,
        message: str,
        authenticate: bool = False,
    ) -> None:
        body = ('{"detail":"' + message + '"}').encode("utf-8")
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
            (b"cache-control", b"no-store"),
        ]
        if authenticate:
            headers.append((b"www-authenticate", b"Bearer"))
        await send({
            "type": "http.response.start",
            "status": status,
            "headers": headers,
        })
        await send({
            "type": "http.response.body",
            "body": body,
        })