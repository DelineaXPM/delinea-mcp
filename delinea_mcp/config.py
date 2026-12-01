import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Default config path should be the project root `config.json`, not the package directory.
# This resolves the package file's parent two levels up to reach the repository root.
DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config.json"


# Plugin manifest mode: ``delinea-mcp --plugin``. Claude Code passes the user's
# settings only as CLAUDE_PLUGIN_OPTION_<KEY> and substitutes "" for a blank
# one. Inherited legacy variables (e.g. a shell DELINEA_BASE_URL) are ignored
# so a blank option can never fall back to a value that would receive the
# keychain password.
_PLUGIN_OPTIONS = {
    "PLATFORM_HOSTNAME": "platform_hostname",
    "DELINEA_USERNAME": "delinea_username",
    "DELINEA_PASSWORD": "delinea_password",
    "DELINEA_BASE_URL": "delinea_base_url",
    "PLATFORM_SERVICE_ACCOUNT": "platform_service_account",
    "PLATFORM_SERVICE_PASSWORD": "platform_service_password",
    "PLATFORM_TENANT_ID": "platform_tenant_id",
    "DELINEA_TOOL_PRESET": "tool_preset",
    "DELINEA_ENABLED_TOOLS": "enabled_tools",
    "DELINEA_SECRET_REVEAL_MODE": "allow_plaintext_reveal",
}
_SECRET_OPTIONS = {"DELINEA_PASSWORD", "PLATFORM_SERVICE_PASSWORD"}


def manifest_mode() -> bool:
    """True when started as ``delinea-mcp --plugin`` (settings from options only)."""
    return "--plugin" in sys.argv[1:]


def plugin_mode() -> bool:
    """True for manifest mode or the legacy ``DELINEA_MCP_PLUGIN=1`` launch."""
    return manifest_mode() or os.getenv("DELINEA_MCP_PLUGIN") == "1"


def getenv(name: str, default: str | None = None) -> str | None:
    """``os.getenv`` for a setting; in manifest mode read its plugin option only."""
    if not manifest_mode():
        return os.getenv(name, default)
    key = _PLUGIN_OPTIONS.get(name)
    if not key:
        return default
    value = os.getenv(f"CLAUDE_PLUGIN_OPTION_{key.upper()}", default)
    # Passwords are opaque: a leading or trailing space may be part of one.
    if name in _SECRET_OPTIONS or not isinstance(value, str):
        return value
    return value.strip()


def load_config(path: str | Path = DEFAULT_PATH) -> dict[str, Any]:
    file = Path(path)
    if not file.exists():
        return {}
    try:
        config_data = json.loads(file.read_text())
        logger.info("Loaded config from %s", file)
        return config_data
    except Exception:
        logger.exception("Failed to load config from %s", file)
        return {}
