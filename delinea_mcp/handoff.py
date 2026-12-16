"""One-time codes for moving a credential between the server and a user's shell.

Used by the environment-variable tools when the server runs over HTTP and
can't write files on the user's machine. The tool does the Secret Server
work with the server's own session, then returns a script that carries only
a one-time code. The user's script sends that code to ``POST /handoff``:

* ``get``: the server already read the secret; the reply is the shell
  assignments that set the variables.
* ``set``: the request body is the new value; the server writes it to the
  field.

This is the same idea as HashiCorp Vault's response wrapping (also known as
the claim-check pattern). A code unlocks one read or one write of one
secret, works once, and expires after ``CODE_TTL_SECONDS``. The server's
session token never leaves the server, and the code travels in a header so
it doesn't land in access logs.

Codes live in this process's memory: run one server process (the default
``uvicorn.run``), or route a user's requests to the same replica.
"""

import logging
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Any

from delinea_mcp.api import field_path
from delinea_mcp.session import SessionManager

logger = logging.getLogger(__name__)

CODE_TTL_SECONDS = 5 * 60
CODE_HEADER = "X-Delinea-Handoff-Code"
ROUTE = "/handoff"
# Largest value accepted for a field write. Secret fields are small; this
# keeps an unauthenticated route from buffering arbitrary uploads.
MAX_VALUE_BYTES = 64 * 1024
# Unredeemed codes held at once. Get codes hold secret values in memory, so
# the store must not grow without bound when the tools are called in a loop.
MAX_ACTIVE_CODES = 1000
GONE = "This one-time code was already used or has expired; ask the assistant again."


@dataclass
class _Code:
    kind: str  # "get" or "set"
    expires: float
    payload: str = ""  # get: shell assignments to return
    secret_id: int = 0  # set: target secret
    field: str = ""  # set: target field slug
    params: dict | None = None  # set: check-out / comment query params


_codes: dict[str, _Code] = {}
_lock = threading.Lock()


class HandoffBusy(RuntimeError):
    """Too many codes are waiting to be used."""


def _issue(code: _Code) -> str:
    value = secrets.token_urlsafe(32)
    now = time.time()
    with _lock:
        for old in [k for k, c in _codes.items() if c.expires < now]:
            del _codes[old]
        # Refuse rather than evict: dropping a live code would break a
        # script a user is about to run.
        if len(_codes) >= MAX_ACTIVE_CODES:
            raise HandoffBusy(
                "Too many one-time codes are waiting to be used; try again "
                "in a few minutes."
            )
        _codes[value] = code
    return value


def issue_get_code(payload: str) -> str:
    """Hold *payload* (shell assignments) for one ``POST /handoff``."""
    return _issue(_Code("get", time.time() + CODE_TTL_SECONDS, payload=payload))


def issue_set_code(secret_id: int, field: str, params: dict | None) -> str:
    """Allow one write of *field* on *secret_id* through ``POST /handoff``."""
    return _issue(
        _Code(
            "set",
            time.time() + CODE_TTL_SECONDS,
            secret_id=secret_id,
            field=field,
            params=params,
        )
    )


def redeem_code(value: str) -> _Code | None:
    """Remove and return the code, or ``None`` if unknown or expired.

    Removing it before use means two requests racing with one code can't
    both succeed.
    """
    with _lock:
        code = _codes.pop(value, None)
    if code is None or code.expires < time.time():
        return None
    return code


def public_base_url(cfg: dict[str, Any]) -> str | None:
    """URL the user's machine uses to reach this server, or ``None``.

    ``public_url`` wins (for servers behind a reverse proxy); otherwise it is
    built from ``external_hostname``, ``port`` and whether TLS files are set.
    """
    if cfg.get("public_url"):
        return str(cfg["public_url"]).rstrip("/")
    host = cfg.get("external_hostname")
    if not host:
        return None
    port = int(cfg.get("port", 8000))
    scheme = "https" if cfg.get("ssl_keyfile") and cfg.get("ssl_certfile") else "http"
    if (scheme, port) in {("http", 80), ("https", 443)}:
        return f"{scheme}://{host}"
    return f"{scheme}://{host}:{port}"


def _write_field(code: _Code, value: str) -> str:
    session = SessionManager.get()
    kwargs: dict[str, Any] = {"json": {"value": value}}
    if code.params:
        kwargs["params"] = code.params
    session.request(
        "PUT", field_path(code.secret_id, code.field), sensitive=[value], **kwargs
    )
    return f"Field {code.field} updated on secret {code.secret_id}\n"


def mount_handoff_route(app: Any, origin_guard: Any = None) -> None:
    """Add ``POST /handoff`` to a FastAPI *app*.

    The route takes no OAuth bearer: the user's shell has none, and the
    one-time code is the credential.
    """
    from fastapi import Depends, Request
    from fastapi.responses import PlainTextResponse
    from starlette.concurrency import run_in_threadpool

    deps = [Depends(origin_guard)] if origin_guard else []

    @app.post(ROUTE, dependencies=deps, include_in_schema=False)
    async def handoff(request: Request) -> PlainTextResponse:
        code = redeem_code(request.headers.get(CODE_HEADER, ""))
        if code is None:
            return PlainTextResponse(GONE + "\n", status_code=404)
        if code.kind == "get":
            return PlainTextResponse(code.payload)

        too_large = PlainTextResponse("Value too large.\n", status_code=413)
        declared = request.headers.get("content-length", "")
        if declared.isdigit() and int(declared) > MAX_VALUE_BYTES:
            return too_large
        # Count while streaming: a chunked request has no Content-Length.
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_VALUE_BYTES:
                return too_large
        try:
            # Same as a file: source in local mode: a trailing newline is
            # dropped.
            value = body.decode("utf-8").rstrip("\r\n")
        except UnicodeDecodeError:
            return PlainTextResponse("Value must be UTF-8 text.\n", status_code=400)
        try:
            message = await run_in_threadpool(_write_field, code, value)
        except Exception as exc:
            # Neither the value nor the exception text (which can echo it)
            # goes to the log or to this unauthenticated caller.
            logger.error("Handoff field write failed (%s)", type(exc).__name__)
            status = getattr(exc, "status_code", None)
            reason = f" (HTTP {status})" if status else ""
            return PlainTextResponse(
                f"Secret Server didn't accept the update{reason}. "
                "Check the secret's permissions and the server log.\n",
                status_code=502,
            )
        return PlainTextResponse(message)
