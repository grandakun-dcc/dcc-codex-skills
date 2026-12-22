# ZBrush MCP

## Architecture

- The stdio server communicates with the ZBrush-side Python bridge over TCP loopback.
- Keep the default ZBrush bridge at `127.0.0.1:9876`. When both applications are installed, configure [Blender](blender.md) on a separate port, normally `127.0.0.1:9877`.
- Match `ZBRUSH_BRIDGE_HOST` to `DCC_MCP_ZBRUSH_SOCKET_HOST`. Confirm the listener belongs to ZBrush before sending commands.
- `ZBRUSH_BRIDGE_PORT` on the MCP server and `DCC_MCP_ZBRUSH_SOCKET_PORT` in the ZBrush-side bridge must resolve to the same port.
- The stable command entry is `zbrush-mcp serve` after repository installation.

Locate `zbrush-mcp` with `Get-Command` or the MCP client configuration. Do not assume a source checkout or user-specific install root.

## Start the Runtime

1. Start ZBrush with Python plugin support.
2. Confirm the repository bridge files are installed in the active ZBrush Python plugin directory and loaded.
3. Run `zbrush-mcp doctor`; it is read-only and checks bridge reachability.

## Handshake

1. Call `zbrush_session` and require a live, non-busy session with the expected process ID and socket endpoint.
2. Call `zbrush_scene` or `zbrush_stats` and require data from the expected document or active subtool.

Do not use destructive smoke tests merely to prove connectivity. If the bridge reports busy or a timeout, inspect ZBrush for modal dialogs or a still-running request before retrying.

## Cleanup

Stop only the stdio server or ZBrush process started for the task. Preserve installed bridge files and any pre-existing ZBrush document or session.
