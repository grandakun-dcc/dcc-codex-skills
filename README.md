# DCC Codex Skills

Public Codex skills for DCC MCP connection diagnostics and reusable 3D production workflows.

## Skills

| Skill | Purpose |
|---|---|
| `dcc-mcp-connections` | Choose the host by task, deploy only required components, and validate Maya, Photoshop, Substance Painter, Marmoset Toolbag, Blender, and ZBrush MCP connections. |
| `marmoset-quick-bake` | Bake normal, AO, and alpha maps through Marmoset Toolbag MCP. |
| `split-mesh-by-uv` | Split Maya meshes by UV island and create Blender comparison outputs. |
| `blender-game-lowpoly-cage` | Produce and validate game low-poly meshes, UVs, and matching bake cages in Blender. |

## Install

Install one or more skills with Codex's built-in skill installer:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py" `
  --repo grandakun-dcc/dcc-codex-skills `
  --ref v1.1.0 `
  --path skills/dcc-mcp-connections skills/marmoset-quick-bake
```

The installer does not overwrite an existing skill directory. Back up or remove an older copy before reinstalling, then restart Codex.

## Scope

This repository contains only skill instructions and their supporting scripts or references. It does not install the DCC applications or MCP servers. Use the [deployment guide](skills/dcc-mcp-connections/references/deployment.md) for a selected host. Follow the licenses of the required MCP implementations.

## Versioning

Repository tags pin a tested skill collection. Use tags rather than the moving `main` branch for shared installations.
