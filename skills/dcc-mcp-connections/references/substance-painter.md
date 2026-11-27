# Substance 3D Painter MCP

## Architecture

The external stdio server and the Painter-side plugin or worker are separate. A running Python process does not prove that Painter is connected. Discover the installation from the MCP client configuration or the package-generated `mcp.json`; do not assume a user-specific directory.

## Start the Runtime

Use the installed package's `start_painter.ps1 -KeepAlive` launcher when it is available. Read the installed launcher before running it because package layout and environment variables can change between versions.

Painter is a GUI application in this workflow. Background operation means a managed or minimized GUI worker, not a truly headless Painter process. Preserve an existing user-open project.

## Handshake

1. Call `painter_status` and require a connected successful result.
2. Verify the returned Painter version and project identity.
3. Call a second read-only operation such as `painter_observe` with image capture disabled or a minimal limit.

## Mutation Recovery

If an edit loses its connection, do not repeat it blindly. Query its request ID or inspect project state first because the Painter-side action may have completed before the response was lost.

## Cleanup

Close only the worker started for the task. Preserve user-open Painter projects and the pre-existing MCP bridge. Remove only task-owned launcher and probe state.
