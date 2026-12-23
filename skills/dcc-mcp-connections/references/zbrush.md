# ZBrush MCP

Use this deployment only with ZBrush 2026 or later. Verify the host version before installing, starting or calling the bridge.

## Architecture

- The stdio server communicates with the ZBrush-side Python bridge over TCP loopback.
- Grandakun v0.2.0 defaults to `127.0.0.1:9877` with or without [Blender](blender.md). Blender keeps `127.0.0.1:9876`. Earlier ZBrush versions used 9876. Verify both versions and any overrides before connecting.
- Match `ZBRUSH_BRIDGE_HOST` to `DCC_MCP_ZBRUSH_SOCKET_HOST`. Confirm the listener belongs to ZBrush before sending commands.
- `ZBRUSH_BRIDGE_PORT` on the MCP server and `DCC_MCP_ZBRUSH_SOCKET_PORT` in the ZBrush-side bridge must resolve to the same port.
- The stable command entry is `zbrush-mcp serve` after repository installation.

Locate `zbrush-mcp` with `Get-Command` or the MCP client configuration. Do not assume a source checkout or user-specific install root.

## Start the Runtime

1. For an upgrade, back up the plugin files and follow the [installation guide](https://github.com/grandakun-dcc/zbrush-mcp/tree/v0.2.0). Update the server and the bundled `dcc_mcp_zbrush_socket_bridge.py` together. Preserve existing `init.py` content and a single bootstrap block.
2. Check both port overrides before starting ZBrush with Python plugin support. Remove stale overrides or set both sides to the same free port. Restart ZBrush and reload the MCP client after changes. The MCP server environment cannot set variables in a running ZBrush process.
3. Check the listener owner. Run `zbrush-mcp doctor --port 9877` for the default deployment or pass the verified custom port. A successful check proves TCP reachability only.

## Handshake

1. Call `zbrush_session` and require a live, non-busy session with the expected process ID and socket endpoint.
2. Call `zbrush_scene` or `zbrush_stats` and require data from the expected document or active subtool.

Do not use destructive smoke tests merely to prove connectivity. If the bridge reports busy or a timeout, inspect ZBrush for modal dialogs or a still-running request before retrying.

## Cleanup

Stop only the stdio server or ZBrush process started for the task. Preserve installed bridge files and any pre-existing ZBrush document or session.
