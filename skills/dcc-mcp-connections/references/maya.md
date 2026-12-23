# Maya MCP

## Architecture

- The MCP server runs outside Maya and communicates with Maya through a loopback `commandPort`.
- The default port is `7001`.
- A running stdio server does not prove that Maya has opened the command port.

Use the installed MCP client configuration, `Get-Command maya-mcp`, or the active Python environment to locate the server. Do not assume a repository checkout or user-specific path.

## Start the Runtime

Reuse the current session. If startup is required, verify a non-elevated user context before launching Maya, mayabatch or mayapy. For a missing command port, run the complete `scripts/enable_commandport.py` supplied by the installed Maya MCP version in Maya's Python Script Editor. Reuse its Maya-version compatibility handling instead of constructing an ad-hoc command port.

Maya GUI is the normal supported runtime. Use `mayapy` only when the installed repository explicitly provides and documents a headless launcher for that version; license checkout and GUI-only operations can still make headless execution unsuitable.

## Handshake

1. Call `health.check` and require an `ok` result.
2. Call `scene.info` and require a response from the expected live scene.
3. Optionally call a second narrow read such as `nodes.list` when scene identity is ambiguous.

Tool namespaces may translate dots to underscores. Discover the registered tool names rather than assuming a client-specific spelling.

## Troubleshooting

- If the server starts but health fails, verify Maya is running and port `7001` is listening on loopback.
- If a different port is configured, confirm both the command-port helper and MCP server use the same value.
- Do not enable raw script execution merely to test connectivity.
- Preserve unsaved scenes and any Maya instance that was already running before the task.

## Cleanup

Stop only the server or Maya process started for the task. Remove task-owned probes and temporary launchers, and leave the installed command-port helper and user configuration intact.
