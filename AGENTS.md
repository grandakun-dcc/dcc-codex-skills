# Repository guidance

- Keep this repository public and free of credentials, internal URLs, project paths, user names, and machine-specific absolute paths.
- Put each installable skill under `skills/dcc-3d/[category/]<skill-name>` with a valid `SKILL.md`.
- Keep DCC-specific procedures in focused references linked from the skill entrypoint.
- Validate every skill with the Codex `quick_validate.py` helper before release.
- Use repository tags for shared installations.

## 维护方式

- 工序放套件根，专项至多一层分类。分类目录不放 SKILL.md，一个文件夹只承载一个入口。
- 修改前按职责和输入输出查重，优先向已有能力补资料。改动调用、交接或验收条件时更新本技能的注册声明、制作指南及相关测试。更改前看使用者，退役时迁移引用并提供替代方式。
- 同一版本复验依赖、必读资料、反例和缺依赖时的停止行为。独立调用和自动进入生产分开验收。未通过实例验收的观察不能升为标准。发布共享版本使用已核准的集合标签。
