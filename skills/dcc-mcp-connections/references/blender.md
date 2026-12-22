# Blender MCP

## Architecture

- The MCP package can be running while Blender is absent.
- Standalone Blender uses loopback port `9876`. On a new shared installation, keep ZBrush at `127.0.0.1:9876` and use `127.0.0.2:9876` for Blender. Respect an existing verified custom pair.
- Match the add-on preferences **Bind Address** and scene panel port to the server's `--host` and `--port` (or `BLENDER_HOST` and `BLENDER_PORT`). Leave remote connections disabled.
- A connection error means the Blender add-on socket is unavailable, not necessarily that the MCP package is unregistered.

Locate Blender from an existing process, registered installation, `Get-Command`, or an explicit user-provided path. Do not assume a particular Blender version or installation directory.

## Start the Runtime

Use the package-supported setup command for the pinned version, commonly:

```powershell
uvx mcp-for-blender setup
```

Check the installed version and follow the [catalog deployment steps](https://github.com/grandakun-dcc/dcc-mcp-catalog#blender-and-zbrush). For the shared plan use `--host 127.0.0.2 --port 9876`. Restart the listener and reload the MCP client after changes. Start a regular Blender process minimized because the add-on uses the GUI main thread.

Check for a saved scene port and confirm which process owns the actual listener. Stop on a wildcard listener, an unexpected owner or an unsupported address. Use an explicitly agreed free port on both sides if a separate loopback address is unavailable. Never patch the add-on source or enable remote access to resolve a collision.

## Handshake

1. Call `get_addon_status` and require the expected live Blender/add-on state.
2. Call `get_scene_info` and require a response from the expected scene.

Discover the registered namespace and exact tool names instead of assuming client-specific prefixes.

## Cleanup

Close only the Blender process started for the task, verify its socket is released, and preserve any external MCP bridge or user-open Blender instance.
