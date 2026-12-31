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

集合版本 `v2.1.0` 包含 5 个可独立使用的技能。安装路径从 `skills/<名称>` 迁移到上表列出的 `skills/dcc-3d/` 目录。使用旧版时请按对应标签的目录安装。

需要独立入口时，可在 CC Switch 的仓库页选择单项，或运行下面的命令。已有工作副本由统一入口读取时，跳过直接安装，避免同名技能重复出现。升级前先核对本地修改。

Install one or more skills with Codex's built-in skill installer:

```powershell
$ReleaseTag = 'v2.1.0'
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

集合发布时，在同一次提交中更新 `VERSION`、上方版本与入口数及安装示例。合入 main 后由 Actions 校验并发布对应标签、完整 ZIP 和 SHA256SUMS.txt。普通提交只做校验，已发布标签保持不变。
