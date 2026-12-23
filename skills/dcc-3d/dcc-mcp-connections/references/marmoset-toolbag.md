# Marmoset Toolbag MCP

## Architecture

- The external stdio server communicates with a Toolbag plugin over loopback HTTP.
- The default plugin port is `18770`.
- The plugin records its current port and per-session token under the user's `.toolbag-mcp` directory.

Locate `toolbag-mcp` with `Get-Command`, `uv tool dir --bin`, or the MCP client configuration. Locate Toolbag from an existing process, its registered installation, or an explicit user-provided path. Do not hard-code a drive or user profile.

## Start the Runtime

Run `toolbag-mcp doctor` first. If the plugin is installed but Toolbag is not running, start Toolbag normally and open the Toolbag MCP plugin. Repository-supported direct plugin startup may also pass the installed plugin's `__main__.py` to `toolbag.exe`; resolve both paths dynamically and track the new PID.

Toolbag requires its GUI and main-thread callbacks. A listening port alone does not prove scene actions can run, especially when a modal dialog is open or another plugin owns the periodic callback.

## Handshake

1. Call `status` and require the expected live Toolbag instance.
2. Call `scene_info` and require a real scene response.
3. Confirm the plugin call counter advances when that field is available.

`doctor`, an HTTP response, or `status` alone is not a complete handshake.

## Troubleshooting

- If `status` works but `scene_info` stalls, inspect modal dialogs, window state, job state, plugin conflicts, and active socket ownership before reinstalling.
- A second Toolbag instance must use a different configured port.
- Do not enable arbitrary Python execution merely for connection testing.

## Cleanup

Stop only the Toolbag process started for the task. Remove task-owned probes and stale task-owned job state. Preserve the installed plugin, `.toolbag-mcp` configuration, and any pre-existing bridge process.
