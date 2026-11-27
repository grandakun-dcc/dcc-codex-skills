# Blender MCP

## Architecture

- The MCP package can be running while Blender is absent.
- The upstream default add-on socket is loopback port `9876`. When Blender and ZBrush MCP are installed together, reserve `9876` for ZBrush and use `9877` for Blender.
- Set the Blender add-on panel port and the MCP server `--port` argument or `BLENDER_PORT` environment variable to the same value.
- A connection error means the Blender add-on socket is unavailable, not necessarily that the MCP package is unregistered.

Locate Blender from an existing process, registered installation, `Get-Command`, or an explicit user-provided path. Do not assume a particular Blender version or installation directory.

## Start the Runtime

Use the package-supported setup command for the pinned version, commonly:

```powershell
uvx mcp-for-blender setup
```

Confirm the command from the installed package before running it. For a shared Blender/ZBrush installation, register the server with `--port 9877`, then set the Blender N-panel port to `9877` before connecting. The add-on normally depends on Blender's GUI main thread, so start a regular Blender process in the background or minimized rather than assuming true `--background` mode will host the socket.

## Handshake

1. Call `get_addon_status` and require the expected live Blender/add-on state.
2. Call `get_scene_info` and require a response from the expected scene.

Discover the registered namespace and exact tool names instead of assuming client-specific prefixes.

## Cleanup

Close only the Blender process started for the task, verify its socket is released, and preserve any external MCP bridge or user-open Blender instance.
