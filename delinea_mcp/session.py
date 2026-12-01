"""Session management for Delinea API."""

from __future__ import annotations

from delinea_mcp.api import DelineaSession
from delinea_mcp.config import manifest_mode, plugin_mode


class SessionManager:
    """Manages the Delinea API session lifecycle.

    This class provides a centralized way to manage the DelineaSession instance,
    making it easier to initialize, access, and mock in tests.
    """

    _session: DelineaSession | None = None

    @classmethod
    def init(cls, session: DelineaSession) -> None:
        """Initialize the session manager with a DelineaSession instance.

        Parameters
        ----------
        session : DelineaSession
            The authenticated Delinea API session to use.
        """
        cls._session = session

    @classmethod
    def get(cls) -> DelineaSession:
        """Get the current session instance.

        Returns
        -------
        DelineaSession
            The active Delinea API session.

        Raises
        ------
        RuntimeError
            If the session has not been initialized via init().
        """
        if cls._session is None:
            if manifest_mode():
                raise RuntimeError(
                    "Delinea session not initialized: the plugin's Client ID or "
                    "Client secret is blank. Enter them under /plugin → Delinea "
                    "→ configure, then reconnect with /mcp."
                )
            if plugin_mode():
                raise RuntimeError(
                    "Delinea session not initialized: the DELINEA_USERNAME or "
                    "DELINEA_PASSWORD environment variable is blank. Set both "
                    "for this server, then reconnect with /mcp."
                )
            raise RuntimeError("Delinea session not initialised")
        return cls._session
