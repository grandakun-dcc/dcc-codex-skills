---
name: dcc-mcp-connections
description: Use when connecting to, starting, diagnosing, repairing, validating, or calling Maya, Photoshop, Substance 3D Painter, Marmoset Toolbag, Blender, or ZBrush MCP integrations on Windows, especially when a registered MCP server cannot reach the live DCC runtime.
---

# DCC MCP Connections

Read this file completely before a Maya, Photoshop, Substance Painter, Marmoset Toolbag, Blender, or ZBrush MCP call. Then read only the reference for the DCC being used.

## Core Model

Every integration has two boundaries:

1. The MCP bridge/server visible to Codex.
2. The plugin or runtime inside the DCC.

A registered MCP namespace, running bridge process, state file, or listening port proves only part of the chain. A valid handshake requires:

1. A status/health tool succeeds.
2. A second read-only DCC operation succeeds.
3. Returned data identifies the expected live runtime, scene, or project.

Do not ask the user to click a connect button before checking the repository-supported background startup path. Preserve pre-existing bridge processes and DCC instances. Track every process started for testing by PID and close only those processes.

## Routing

- Maya MCP: read [references/maya.md](references/maya.md).
- Photoshop or PS MCP: read [references/photoshop.md](references/photoshop.md).
- Substance 3D Painter or SP MCP: read [references/substance-painter.md](references/substance-painter.md).
- Marmoset Toolbag, Toolbag, or 八猴 MCP: read [references/marmoset-toolbag.md](references/marmoset-toolbag.md).
- Blender MCP: read [references/blender.md](references/blender.md).
- ZBrush MCP: read [references/zbrush.md](references/zbrush.md).

## Common Workflow

1. Inventory current DCC processes, bridge processes, state files, and relevant ports.
2. Call the native status/health tool once before starting anything.
3. If unavailable, use the documented background launcher in the relevant reference.
4. Poll an observable readiness condition instead of relying on a fixed sleep.
5. Run the two-call handshake defined in the reference.
6. For mutating work, distinguish a transport failure from an action failure. Do not repeat an edit whose outcome is unknown without recovering its request/job ID.
7. After testing, stop only task-owned runtimes and remove probes, temporary scripts, logs, test venvs, stale task-owned state, and test ports.

## Reporting Contract

For each DCC, report these separately:

- Bridge registered/running
- DCC runtime started
- Status/health result
- Second read-only call result
- Headless/background limitation
- Cleanup state

Do not say "connected" when only a process or port exists.
