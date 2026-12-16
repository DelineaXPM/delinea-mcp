"""One-time-code handoff for the environment-variable tools over HTTP."""

import importlib
import json
import logging
import os
import re
import sys
import types

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from delinea_mcp import handoff, tools
from delinea_mcp.session import SessionManager
from tests.test_v2_review_fixes import FakeSession

URL = "https://mcp.example.com/handoff"


class WritableSession(FakeSession):
    def request(self, method, path, **kwargs):
        if method == "PUT":
            self.calls.append((method, path, kwargs))
            if kwargs["json"]["value"] == "boom":
                raise RuntimeError("API rejected value boom")
            return None
        return super().request(method, path, **kwargs)


@pytest.fixture
def session(monkeypatch):
    s = WritableSession()
    monkeypatch.setattr(SessionManager, "_session", s)
    monkeypatch.setitem(tools._CFG, "transport_mode", "sse")
    monkeypatch.delitem(tools._CFG, "script_delivery", raising=False)
    monkeypatch.setitem(tools._CFG, "public_url", "https://mcp.example.com/")
    monkeypatch.setattr(handoff, "_codes", {})
    return s


@pytest.fixture
def client():
    app = FastAPI()
    handoff.mount_handoff_route(app)
    return TestClient(app)


def _code(script: str) -> str:
    return re.search(r"X-Delinea-Handoff-Code'?\s*[:=]\s*'?([\w-]+)", script).group(1)


def _post(client, code, body=None):
    return client.post(handoff.ROUTE, headers={handoff.CODE_HEADER: code}, content=body)


@pytest.mark.parametrize("shell", ["bash", "powershell"])
def test_get_script_holds_only_a_code(session, client, shell):
    script = tools.get_secret_environment_variable(7, shell)
    assert URL in script
    for leak in (FakeSession.token, "hunter2"):
        assert leak not in script
    code = _code(script)

    first = _post(client, code)
    assert first.status_code == 200
    assert "SECRET_PASSWORD_7" in first.text and "hunter2" in first.text

    again = _post(client, code)
    assert again.status_code == 404
    assert "hunter2" not in again.text


@pytest.mark.parametrize("shell", ["bash", "powershell"])
def test_set_script_writes_once(session, client, shell):
    script = tools.set_secret_field_environment_variable(
        7, "api-key", shell, source="env:MY_KEY", comment="CHG-1"
    )
    assert FakeSession.token not in script and URL in script
    code = _code(script)

    assert _post(client, code, b"s3cret\n").status_code == 200
    method, path, kwargs = session.calls[-1]
    assert (method, path) == ("PUT", "/v1/secrets/7/fields/api-key")
    assert kwargs["json"] == {"value": "s3cret"}
    assert kwargs["params"]["autoComment"] == "CHG-1"

    assert _post(client, code, b"again").status_code == 404
    assert len([c for c in session.calls if c[0] == "PUT"]) == 1


def test_unknown_missing_and_expired_codes(session, client):
    assert client.post(handoff.ROUTE).status_code == 404
    assert _post(client, "not-a-code").status_code == 404
    code = handoff.issue_get_code("export X=1")
    handoff._codes[code].expires = 0
    assert _post(client, code).status_code == 404


def test_write_failure_reveals_nothing(session, client, caplog):
    code = handoff.issue_set_code(7, "api-key", None)
    with caplog.at_level(logging.DEBUG):
        resp = _post(client, code, b"boom")
    assert resp.status_code == 502
    for text in (resp.text, caplog.text):
        assert "boom" not in text and "API rejected" not in text


def test_oversized_value_refused(session, client):
    code = handoff.issue_set_code(7, "api-key", None)
    resp = _post(client, code, b"x" * (handoff.MAX_VALUE_BYTES + 1))
    assert resp.status_code == 413
    assert not [c for c in session.calls if c[0] == "PUT"]


def test_oversized_chunked_value_refused(session, client):
    """A chunked body has no Content-Length; the limit still applies."""
    code = handoff.issue_set_code(7, "api-key", None)
    chunks = (b"x" * 4096 for _ in range(handoff.MAX_VALUE_BYTES // 4096 + 2))
    resp = _post(client, code, chunks)
    assert resp.status_code == 413
    assert not [c for c in session.calls if c[0] == "PUT"]


def test_active_codes_are_capped(session, monkeypatch):
    monkeypatch.setattr(handoff, "MAX_ACTIVE_CODES", 2)
    for _ in range(2):
        assert isinstance(tools.get_secret_environment_variable(7, "bash"), str)
    assert "Too many" in tools.get_secret_environment_variable(7, "bash")["error"]
    assert (
        "Too many"
        in tools.set_secret_field_environment_variable(7, "k", "bash")["error"]
    )
    assert len(handoff._codes) == 2
    # Expired codes free their slots.
    for c in handoff._codes.values():
        c.expires = 0
    assert isinstance(tools.get_secret_environment_variable(7, "bash"), str)


def test_cmd_and_missing_public_url_refused(session, monkeypatch):
    assert "powershell" in tools.get_secret_environment_variable(7, "cmd")["error"]
    assert (
        "powershell"
        in tools.set_secret_field_environment_variable(7, "k", "cmd")["error"]
    )
    monkeypatch.delitem(tools._CFG, "public_url")
    assert "public_url" in tools.get_secret_environment_variable(7, "bash")["error"]
    assert (
        "public_url"
        in tools.set_secret_field_environment_variable(7, "k", "bash")["error"]
    )
    assert handoff._codes == {}


def test_public_base_url():
    assert handoff.public_base_url({}) is None
    assert handoff.public_base_url({"external_hostname": "h"}) == "http://h:8000"
    assert (
        handoff.public_base_url(
            {
                "external_hostname": "h",
                "port": 443,
                "ssl_keyfile": "k",
                "ssl_certfile": "c",
            }
        )
        == "https://h"
    )
    assert handoff.public_base_url({"public_url": "https://p/x/"}) == "https://p/x"


def test_plain_http_warns_except_loopback(session, monkeypatch):
    monkeypatch.setitem(tools._CFG, "public_url", "http://mcp.example.com")
    assert "plain HTTP" in tools.get_secret_environment_variable(7, "bash")
    monkeypatch.setitem(tools._CFG, "public_url", "http://localhost:8000")
    assert "plain HTTP" not in tools.get_secret_environment_variable(7, "bash")


@pytest.mark.parametrize("path", ["/handoff", "/handoff/"])
@pytest.mark.parametrize("auth_mode", ["none", "oauth"])
def test_server_mounts_route_and_debug_log_skips_it(
    monkeypatch, tmp_path, caplog, auth_mode, path
):
    cfg = {"auth_mode": auth_mode, "transport_mode": "sse", "debug": True}
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    monkeypatch.chdir(tmp_path)
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
    sys.modules.pop("server", None)
    server = importlib.import_module("server")
    captured = {}
    monkeypatch.setitem(
        sys.modules,
        "uvicorn",
        types.SimpleNamespace(run=lambda app, **kw: captured.update(app=app)),
    )
    server.run_server(["--config", "config.json"])
    monkeypatch.setattr(handoff, "_codes", {})
    monkeypatch.setattr(SessionManager, "_session", WritableSession())
    code = handoff.issue_set_code(7, "api-key", None)

    with caplog.at_level(logging.DEBUG):
        resp = TestClient(captured["app"]).post(
            path, headers={handoff.CODE_HEADER: code}, content=b"s3cret"
        )
    assert resp.status_code == 200
    assert "s3cret" not in caplog.text and code not in caplog.text
