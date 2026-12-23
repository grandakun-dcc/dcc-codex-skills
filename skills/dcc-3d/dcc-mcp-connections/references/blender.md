# Blender MCP

## Architecture

- The MCP package can be running while Blender is absent.
- Keep Blender on its upstream loopback port `127.0.0.1:9876`, including when [ZBrush](zbrush.md) is installed. Grandakun ZBrush v0.2.0 uses `127.0.0.1:9877`.
- Match the add-on preferences **Bind Address** and **Port** (2.7.0) to the server's `--host` and `--port` (or `BLENDER_HOST` and `BLENDER_PORT`). Leave remote connections disabled.
- A connection error means the Blender add-on socket is unavailable, not necessarily that the MCP package is unregistered.

Locate Blender from an existing process, registered installation, `Get-Command`, or an explicit user-provided path. Do not assume a particular Blender version or installation directory.

## Start the Runtime

For a missing add-on, use the executable installed from the [locked checkout](deployment.md).
Run `mcp-for-blender install-addon` in that environment. Specify `--addons-dir`
for the target version when needed. Keep the server and add-on on the same
catalog revision.

Check the installed version and follow the [catalog deployment steps](https://github.com/grandakun-dcc/dcc-mcp-catalog#blender-and-zbrush). For the default configuration, set the Blender panel port to `9876` and use `--host 127.0.0.1 --port 9876`. Check for old scene overrides and move older ZBrush installations off this port before switching. Restart the listener and reload the MCP client after changes. Start a regular Blender process minimized because the add-on uses the GUI main thread.

On older releases check for a saved scene port and confirm which process owns the actual listener. Stop on a wildcard listener or an unexpected owner. If `9876` is occupied, identify the owner before changing either application. Preserve an intentional custom port when both ends agree. Never patch the add-on source or enable remote access to resolve a collision.

## Handshake

1. Call `get_addon_status` and require the expected live Blender/add-on state.
2. Call `get_scene_info` and require a response from the expected scene.

Discover the registered namespace and exact tool names instead of assuming client-specific prefixes.

## Cleanup

Close only the Blender process started for the task, verify its socket is released, and preserve any external MCP bridge or user-open Blender instance.
