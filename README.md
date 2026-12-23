# DCC Codex Skills

Public Codex skills for DCC MCP connection diagnostics and reusable 3D production workflows.

## Skills

[制作与协作指南](production-guide.md) · 每项可单独定位，按任务读取正文和必要资料。

| 调用名 | 用途 | 分类 |
|---|---|---|
| [marmoset-quick-bake](skills/dcc-3d/materials/marmoset-quick-bake/SKILL.md) | Toolbag 烘焙 | materials |
| [blender-game-lowpoly-cage](skills/dcc-3d/modeling/blender-game-lowpoly-cage/SKILL.md) | 低模与烘焙笼 | modeling |
| [split-mesh-by-uv](skills/dcc-3d/modeling/split-mesh-by-uv/SKILL.md) | 按 UV 拆件 | modeling |
| [dcc-mcp-connections](skills/dcc-3d/dcc-mcp-connections/SKILL.md) | 软件连接 | process |
| [dcc-model-review](skills/dcc-3d/validation/dcc-model-review/SKILL.md) | 模型独立复核 | validation |

## Install

以下目录适用于本地重构版。待此版发布后，将 $ReleaseTag 设为包含该目录结构的正式标签，再使用下列命令。历史标签请按该版本的说明安装。CC Switch 在仓库页按入口选择安装，目标只选 Codex。先核对来源，目录已经占用时不要覆盖。开发工作副本和发布副本每次只选其中一份。

Install one or more skills with Codex's built-in skill installer:

```powershell
python "$env:USERPROFILE\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py" `
  --repo grandakun-dcc/dcc-codex-skills `
  --ref $ReleaseTag `
  --path skills/dcc-3d/dcc-mcp-connections skills/dcc-3d/materials/marmoset-quick-bake
```

The installer does not overwrite an existing skill directory. Back up or remove an older copy before reinstalling, then restart Codex.

## Scope

This repository contains only skill instructions and their supporting scripts or references. It does not install the DCC applications or MCP servers. Use the [deployment guide](skills/dcc-3d/dcc-mcp-connections/references/deployment.md) for a selected host. Follow the licenses of the required MCP implementations.

## Versioning

Repository tags pin a tested skill collection. Use tags rather than the moving `main` branch for shared installations.
