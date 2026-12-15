"""Start the Delinea MCP server for the Claude Code plugin.

plugin.json runs this file with `uv run --frozen` from the plugin's uv.lock,
so the installed delinea-mcp and its dependencies are the reviewed ones.
"""

import sys

# delinea_mcp reads plugin mode from sys.argv at import time.
if "--plugin" not in sys.argv[1:]:
    sys.argv.append("--plugin")

from delinea_mcp.server import main

main()
