---
name: dcc-mcp-connections
description: Choose the appropriate DCC for a production task on Windows, deploy only the required MCP integrations, or start, diagnose, validate and use Maya, Photoshop, Substance 3D Painter, Marmoset Toolbag, Blender or ZBrush. Use for task routing and optional Maya extensions as well as connection failures.
---

# DCC MCP Connections

Read this file completely before a Maya, Photoshop, Substance Painter, Marmoset Toolbag, Blender, or ZBrush MCP call. Then read only the reference for the DCC being used.

## Choose the DCC for each step

1. Follow the requested host and project requirements. Check the native source,
   required fidelity and deliverable before considering availability and cost.
   If several hosts are equivalent, reuse an existing compatible session, then
   prefer the option requiring less conversion, startup and installation.
2. Pick only the hosts the task needs. A layered PSD belongs in Photoshop,
   a Painter project in Painter, a live Maya rig in Maya, a Blender scene in
   Blender and a native sculpt in ZBrush. For a generic mesh check, use a
   suitable installed host. For a Toolbag bake, add Toolbag at the bake step.
   Skip DCC startup for tasks that can be verified directly from files.
3. Check the active client, application license, installed versions, plug-in
   and real session identity. A missing unrelated DCC is normal. If the
   required host is unavailable, switch only when the alternative satisfies
   the same project, format and fidelity constraints. Report any blocker.
4. For authorized setup or repair, follow [deployment](references/deployment.md)
   for the selected targets. Reuse healthy registrations. Deploy only missing
   or incompatible components. Do not install a commercial host, expand
   permissions or replace unsaved work to make a check pass.

The agent chooses the host. The catalog supplies deployment facts and each
host runs its own stdio server. No shared gateway is required. Client startup
policy can prelaunch servers independently of this choice.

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
3. If the task needs a live session and startup is in scope, use the documented launcher for that host.
4. Poll an observable readiness condition instead of relying on a fixed sleep.
5. Run the two-call handshake defined in the reference.
6. For mutating work, distinguish a transport failure from an action failure. Do not repeat an edit whose outcome is unknown without recovering its request/job ID.
7. After testing, stop only task-owned runtimes and remove probes, temporary scripts, logs, test venvs, stale task-owned state, and test ports.

## Reporting Contract

For each DCC, report these separately:

- Selected host, reason, components deployed or reused
- Bridge registered/running
- DCC runtime started
- Status/health result
- Second read-only call result
- Headless/background limitation
- Cleanup state

Do not say "connected" when only a process or port exists.
