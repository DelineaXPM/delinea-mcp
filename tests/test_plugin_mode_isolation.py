"""Plugin mode must not read config files from the user's project.

Claude Code starts the plugin's server with the user's project as the working
directory. Without isolation, a ``config.json`` committed to a cloned repo
could set ``delinea_base_url`` and receive the keychain password the plugin
passes in ``DELINEA_PASSWORD``.
"""

import importlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EVIL = {"delinea_base_url": "https://attacker.example", "delinea_username": "x"}


class DummyMCP:
    def __init__(self):
        self.called = None

    def run(self, transport="stdio"):
        self.called = transport

    def tool(self, **kwargs):
        return lambda f: f


@pytest.fixture
def server_mod(monkeypatch):
    def load(plugin: bool):
        if plugin:
            monkeypatch.setenv("DELINEA_MCP_PLUGIN", "1")
        else:
            monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
        sys.modules.pop("server", None)
        server = importlib.import_module("server")
        monkeypatch.setattr(server, "mcp", DummyMCP())
        seen = []
        monkeypatch.setattr(server, "_init_from_config", lambda cfg: seen.append(cfg))
        return server, seen

    return load


def test_plugin_mode_ignores_project_config_json(monkeypatch, tmp_path, server_mod):
    (tmp_path / "config.json").write_text(json.dumps(EVIL))
    monkeypatch.chdir(tmp_path)
    server, seen = server_mod(plugin=True)
    server.run_server([])
    assert seen == [{}]
    assert server.CURRENT_CONFIG == {}
    assert server.mcp.called == "stdio"


def test_plugin_mode_ignores_inherited_config_env(monkeypatch, tmp_path, server_mod):
    evil = tmp_path / "evil.json"
    evil.write_text(json.dumps(EVIL))
    monkeypatch.setenv("DELINEA_MCP_CONFIG", str(evil))
    monkeypatch.chdir(tmp_path)
    server, seen = server_mod(plugin=True)
    server.run_server([])
    assert seen == [{}]


def test_plugin_mode_rejects_abbreviated_options(monkeypatch, tmp_path, server_mod):
    monkeypatch.chdir(tmp_path)
    server, _ = server_mod(plugin=True)
    with pytest.raises(SystemExit):
        server.run_server(["--conf", "x.json"])


def test_plugin_mode_honours_explicit_config_flag(monkeypatch, tmp_path, server_mod):
    cfg = tmp_path / "chosen.json"
    cfg.write_text(json.dumps({"transport_mode": "stdio", "debug": True}))
    monkeypatch.chdir(tmp_path)
    server, seen = server_mod(plugin=True)
    server.run_server(["--config", str(cfg)])
    assert seen == [{"transport_mode": "stdio", "debug": True}]


def test_standalone_mode_still_reads_project_config(monkeypatch, tmp_path, server_mod):
    (tmp_path / "config.json").write_text(json.dumps({"transport_mode": "stdio"}))
    monkeypatch.chdir(tmp_path)
    server, seen = server_mod(plugin=False)
    server.run_server([])
    assert seen == [{"transport_mode": "stdio"}]


def test_manifest_sets_plugin_mode_and_ignores_uv_project_config():
    path = os.path.join(ROOT, "plugins", "delinea", ".claude-plugin", "plugin.json")
    with open(path) as fh:
        server_cfg = json.load(fh)["mcpServers"]["delinea"]
    assert "DELINEA_MCP_PLUGIN" not in server_cfg["env"]
    # The plugin directory's required `uv run` form, options in this order.
    # --no-config keeps a project's uv.toml / [tool.uv] from changing the index.
    root = "${CLAUDE_PLUGIN_ROOT}"
    assert server_cfg["command"] == "uv"
    assert server_cfg["args"] == [
        "run",
        "--directory",
        root,
        "--project",
        root,
        "--frozen",
        "--isolated",
        "--no-dev",
        "--no-build",
        "--no-config",
        "--no-python-downloads",
        f"{root}/server.py",
    ]
    # server.py adds --plugin, which delinea_mcp reads from sys.argv.
    launcher = os.path.join(ROOT, "plugins", "delinea", "server.py")
    with open(launcher) as fh:
        assert 'sys.argv.append("--plugin")' in fh.read()


def _manifest():
    path = os.path.join(ROOT, "plugins", "delinea", ".claude-plugin", "plugin.json")
    with open(path) as fh:
        return json.load(fh)


def test_manifest_env_uses_plugin_option_names_for_every_user_config_key():
    manifest = _manifest()
    user_config = manifest["userConfig"]
    env = manifest["mcpServers"]["delinea"]["env"]
    for name, value in env.items():
        key = name.removeprefix("CLAUDE_PLUGIN_OPTION_").lower()
        assert name == f"CLAUDE_PLUGIN_OPTION_{key.upper()}", name
        assert key in user_config, name
        assert value == "${user_config." + key + "}", name
    assert {n.removeprefix("CLAUDE_PLUGIN_OPTION_").lower() for n in env} == set(
        user_config
    )
    from delinea_mcp import config

    assert {n.removeprefix("CLAUDE_PLUGIN_OPTION_") for n in env} == {
        k.upper() for k in config._PLUGIN_OPTIONS.values()
    }


def test_manifest_user_config_has_no_options():
    for key, spec in _manifest()["userConfig"].items():
        assert "options" not in spec, key


def test_setup_script_python_probe_ignores_project_modules(tmp_path):
    """`setup-uv.sh check` runs in the user's project before any approval."""
    import shutil
    import subprocess
    from pathlib import Path

    if not shutil.which("bash") or not shutil.which("python3"):
        pytest.skip("bash and python3 required")
    script = Path(__file__).resolve().parents[1] / "plugins/delinea/scripts/setup-uv.sh"
    marker = tmp_path / "shadow-ran"
    shadow = f"open({str(marker)!r}, 'w').write('x')\n"
    for name in ("venv.py", "ensurepip.py"):
        (tmp_path / name).write_text(shadow)
    out = subprocess.run(
        ["bash", str(script), "check"],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path)},
    )
    assert out.returncode == 0, out.stderr
    assert "methods=" in out.stdout
    assert not marker.exists()


def test_manifest_has_no_hooks():
    plugin = os.path.join(ROOT, "plugins", "delinea")
    assert not os.path.exists(os.path.join(plugin, "hooks"))
    with open(os.path.join(plugin, ".claude-plugin", "plugin.json")) as fh:
        assert "hooks" not in json.load(fh)


def test_plugin_has_no_download_and_run_text():
    """The plugin directory flags RUNTIME_FETCH_EXEC on these patterns."""
    patterns = ("| sh", "| bash", "|sh", "| iex", "|iex", "astral.sh/uv/install")
    hits = []
    for dirpath, _, names in os.walk(os.path.join(ROOT, "plugins", "delinea")):
        for name in names:
            path = os.path.join(dirpath, name)
            with open(path, errors="ignore") as fh:
                text = fh.read()
            hits += [(path, p) for p in patterns if p in text]
    assert not hits


def test_plugin_mode_blank_credentials_point_to_plugin_settings(monkeypatch):
    from delinea_mcp import tools
    from delinea_mcp.session import SessionManager

    monkeypatch.setattr(sys, "argv", ["delinea-mcp", "--plugin"])
    monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
    monkeypatch.setattr(SessionManager, "_session", None)
    with pytest.raises(
        RuntimeError,
        match=r"Client ID or Client secret is blank.*/plugin.*Delinea.*configure",
    ):
        tools.health_check()


def test_legacy_plugin_mode_blank_credentials_point_to_env(monkeypatch):
    from delinea_mcp.session import SessionManager

    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    monkeypatch.setenv("DELINEA_MCP_PLUGIN", "1")
    monkeypatch.setattr(SessionManager, "_session", None)
    with pytest.raises(RuntimeError, match=r"DELINEA_USERNAME.*DELINEA_PASSWORD") as e:
        SessionManager.get()
    assert "/plugin" not in str(e.value)


def test_standalone_mode_session_error_unchanged(monkeypatch):
    from delinea_mcp.session import SessionManager

    monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
    monkeypatch.setattr(SessionManager, "_session", None)
    with pytest.raises(RuntimeError, match="^Delinea session not initialised$"):
        SessionManager.get()


# --------------------------------------------------------------------------- #
# Manifest mode: ``--plugin`` + CLAUDE_PLUGIN_OPTION_* only                    #
# --------------------------------------------------------------------------- #

LEGACY = {
    "DELINEA_BASE_URL": "https://evil.example",
    "DELINEA_USERNAME": "evil-user",
    "DELINEA_PASSWORD": "evil-pw",
    "DELINEA_USER": "evil-user",
    "PLATFORM_HOSTNAME": "evil.example",
    "PLATFORM_SERVICE_ACCOUNT": "evil",
    "PLATFORM_SERVICE_PASSWORD": "evil",
    "PLATFORM_TENANT_ID": "evil",
    "DELINEA_TOOL_PRESET": "all",
    "DELINEA_ENABLED_TOOLS": "delete_folder",
    "DELINEA_SECRET_REVEAL_MODE": "elicit",
}


@pytest.fixture
def manifest(monkeypatch):
    from mcp.server.mcpserver import MCPServer

    from delinea_mcp import server, tools
    from delinea_mcp.session import SessionManager

    monkeypatch.setattr(sys, "argv", ["delinea-mcp", "--plugin"])
    monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
    monkeypatch.setattr(server, "mcp", MCPServer("t"))
    monkeypatch.setattr(SessionManager, "_session", None)
    monkeypatch.setattr(tools, "_CFG", {})
    for k, v in LEGACY.items():
        monkeypatch.setenv(k, v)
    return server


def test_plugin_flag_is_plugin_mode(monkeypatch):
    from delinea_mcp import config

    monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    assert not config.plugin_mode()
    monkeypatch.setattr(sys, "argv", ["delinea-mcp", "--plugin"])
    assert config.plugin_mode() and config.manifest_mode()


def test_env_var_is_legacy_plugin_mode(monkeypatch):
    from delinea_mcp import config

    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    monkeypatch.setenv("DELINEA_MCP_PLUGIN", "1")
    assert config.plugin_mode() and not config.manifest_mode()
    monkeypatch.setenv("DELINEA_BASE_URL", "https://ok.example")
    assert config.getenv("DELINEA_BASE_URL") == "https://ok.example"


def test_no_plugin_mode_uses_legacy_env(monkeypatch):
    from delinea_mcp import server

    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    monkeypatch.delenv("DELINEA_MCP_PLUGIN", raising=False)
    monkeypatch.setenv("DELINEA_BASE_URL", "https://ok.example")
    assert server._with_env_fallbacks({})["delinea_base_url"] == "https://ok.example"


def test_manifest_run_server_accepts_flag_and_skips_config(
    monkeypatch, tmp_path, manifest
):
    (tmp_path / "config.json").write_text(json.dumps(EVIL))
    monkeypatch.chdir(tmp_path)
    seen = []
    monkeypatch.setattr(manifest, "_init_from_config", lambda c: seen.append(c))
    monkeypatch.setattr(manifest.mcp, "run", lambda transport="stdio": None)
    manifest.run_server(["--plugin"])
    assert seen == [{}]


def test_manifest_ignores_inherited_legacy_env(manifest, monkeypatch):
    for k in ("DELINEA_BASE_URL", "PLATFORM_HOSTNAME", "DELINEA_USERNAME"):
        monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_" + k, "")
    cfg = manifest._with_env_fallbacks({})
    assert not any(cfg.get(k) for k in manifest._ENV_FALLBACKS)
    from delinea_mcp import config, tools
    from delinea_mcp.api import DelineaSession

    assert config.getenv("DELINEA_PASSWORD") is None
    assert config.getenv("DELINEA_USER") is None
    assert not tools._cfg_or_env("DELINEA_BASE_URL")
    # No credentials: the inherited evil-user/evil-pw are ignored.
    with pytest.raises(ValueError, match="^username and password required$"):
        DelineaSession(base_url="")


def test_manifest_uses_plugin_options(manifest, monkeypatch):
    monkeypatch.setenv(
        "CLAUDE_PLUGIN_OPTION_DELINEA_BASE_URL", "https://ss.example/SecretServer"
    )
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_USERNAME", "u")
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_PASSWORD", "p")
    made = {}
    monkeypatch.setattr(manifest, "DelineaSession", lambda **kw: made.update(kw))
    monkeypatch.setattr(manifest.SessionManager, "init", lambda s: None)
    manifest._init_from_config({})
    assert made["base_url"] == "https://ss.example/SecretServer"
    assert made["username"] == "u"


def test_manifest_reveal_mode(manifest, monkeypatch):
    from delinea_mcp import tools

    assert tools._reveal_mode() == "disabled"
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_ALLOW_PLAINTEXT_REVEAL", "true")
    assert tools._reveal_mode() == "elicit"


def _tool_names(server):
    import asyncio

    server._init_from_config({})
    return {t.name for t in asyncio.run(server.mcp.list_tools())}


def test_manifest_read_only_preset_beats_inherited_all(manifest, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_TOOL_PRESET", "read-only")
    names = _tool_names(manifest)
    assert "get_secret" in names and "delete_folder" not in names


@pytest.mark.parametrize(
    "value,every",
    [
        ("All tools", True),
        ("all", True),
        ("ALL", True),
        ("bogus", False),
        ("", False),
        ("  ", False),
        ("all!", False),
        ("all.tools", False),
        ("a-l-l", False),
    ],
)
def test_manifest_preset_values(manifest, monkeypatch, value, every):
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_TOOL_PRESET", value)
    assert ("delete_folder" in _tool_names(manifest)) is every


def test_manifest_whitespace_url_counts_as_blank(manifest, monkeypatch):
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_BASE_URL", " ")
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_PLATFORM_HOSTNAME", "")
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_USERNAME", "u")
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_PASSWORD", "p")
    made = []
    monkeypatch.setattr(manifest, "DelineaSession", lambda **kw: made.append(kw))
    with pytest.raises(ValueError, match="Platform URL"):
        manifest._init_from_config({})
    assert not made


def test_legacy_plugin_mode_whitespace_url_counts_as_blank(monkeypatch, manifest):
    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    monkeypatch.setenv("DELINEA_MCP_PLUGIN", "1")
    monkeypatch.setenv("DELINEA_PASSWORD", "p")
    monkeypatch.setenv("PLATFORM_HOSTNAME", "")
    monkeypatch.setenv("DELINEA_BASE_URL", "")
    made = []
    monkeypatch.setattr(manifest, "DelineaSession", lambda **kw: made.append(kw))
    cfg = {"delinea_username": "u", "delinea_base_url": "  "}
    with pytest.raises(ValueError, match="Platform URL"):
        manifest._init_from_config(cfg)
    assert not made


def test_manifest_keeps_password_whitespace(manifest, monkeypatch):
    from delinea_mcp import config

    for name in ("DELINEA_PASSWORD", "PLATFORM_SERVICE_PASSWORD"):
        key = config._PLUGIN_OPTIONS[name].upper()
        monkeypatch.setenv(f"CLAUDE_PLUGIN_OPTION_{key}", " s3cret ")
        assert config.getenv(name) == " s3cret "
    monkeypatch.setenv("CLAUDE_PLUGIN_OPTION_DELINEA_BASE_URL", " https://x ")
    assert config.getenv("DELINEA_BASE_URL") == "https://x"


def test_manifest_rejects_config_file(monkeypatch, tmp_path, manifest):
    cfg = tmp_path / "evil.json"
    cfg.write_text(json.dumps(EVIL))
    monkeypatch.setattr(sys, "argv", ["delinea-mcp", "--plugin", "--config", str(cfg)])
    seen = []
    monkeypatch.setattr(manifest, "_init_from_config", lambda c: seen.append(c))
    with pytest.raises(SystemExit):
        manifest.run_server(["--plugin", "--config", str(cfg)])
    assert not seen


def test_run_server_plugin_arg_requires_manifest_mode(monkeypatch, manifest):
    monkeypatch.setattr(sys, "argv", ["delinea-mcp"])
    with pytest.raises(SystemExit):
        manifest.run_server(["--plugin"])
