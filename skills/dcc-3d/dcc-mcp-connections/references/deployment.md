# Deploy a selected integration

Use the [catalog snapshot](https://github.com/grandakun-dcc/dcc-mcp-catalog/tree/ba22439d1d9258d7f3ecf74a2e1fcc4fe86bce37)
unless the project pins a different tested revision. Read `catalog/servers.yaml`
and `catalog/releases.lock.yaml` together. Treat the catalog commit, component
commit and package version as separate identifiers. Use the locked forks.
Do not upgrade a working client merely because a development branch advanced.

Use the [live version index](https://github.com/grandakun-dcc/dcc-mcp-catalog/blob/main/docs/versions.md) to compare revisions. Only for an explicitly selected candidate, pass `-Candidate` to both bootstrap and doctor. Keep the default lock otherwise.

## Plan and check

- Inventory the active client's enabled entries, actual commands, versions,
  host installations and sessions first. Avoid printing credentials. Preserve
  intentional custom paths and ports. Never add a second alias for one service.
- For an existing install, check the client directly. Source checkouts are optional.
  With a catalog checkout, use its root as the working directory. The helper
  needs Python with PyYAML (also tomli on 3.10). Use the configured Maya MCP
  Python for installed adapter checks. Do not install these helper dependencies
  in a host application's embedded interpreter.
- Pick `maya`, `painter`, `toolbag`, `blender`, `zbrush` or `photoshop` per step.
  Use comma-separated targets for a genuinely multi-host task. Request
  `xiaota`, `hairpin` or `openai_gen_maya` only for required private features.
  Each adapter includes Maya core. Respect disabled extensions and access limits.

```powershell
# Example for a layered PSD. Set the target from the current task.
$target = 'photoshop'
$python = (Get-Command python).Source
$config = Join-Path $HOME '.codex/config.toml'
& $python scripts/validate_catalog.py --target $target --plan
.\scripts\doctor.ps1 -Python $python -ClientConfig $config -Target $target
```

Check exit codes and identify the actual gap. If sources are needed, preview
`.\scripts\bootstrap.ps1 -Python $python -Target $target -DryRun` first.
Review the origin, destination, local edits and locked commit. Run without
`-DryRun` only for an authorized source installation. It prepares checkouts
beside the catalog by default. Verify with `.\scripts\doctor.ps1 -Python $python
-Target $target -SkipInstalledExtensions`. Reserve `-All` for release maintenance.

## Deploy missing components

Follow the selected checkout's installer and license requirements. Use the
matching [host reference](../SKILL.md#routing) for startup and live checks.

| Target | Setup from the locked source |
| --- | --- |
| Maya | Use a dedicated Python environment. Bootstrap with `-InstallExtensions` and that interpreter for core plus selected adapters. Check adapter Entry Points, host scripts, UTF-8 and command port. Keep one Maya service. |
| Painter | Run `install.ps1` with external Python. Back up the generated `mcp.json` outside the checkout and apply its command, args and environment. Preserve personal edits. Use the matching worker. |
| Toolbag | Install the local package with `uv tool install`, run the installed `toolbag-mcp install --copy` for Toolbag 5 and check `doctor`. |
| Blender | Install the local package into a dedicated Python environment, then use its `mcp-for-blender install-addon` for the target version. |
| ZBrush | Verify 2026 or later. Use `scripts/install.ps1` with the locked source. Back up and update the matching Python bridge and startup import separately. |
| Photoshop | Use Node.js 22 or later. Run `npm ci` and `npm run check` in `photoshop-mcp-imt`. Point Node at the built `dist/index.js`. Use the compact facade and enable UXP only when needed. |

Back up the client file, merge only the required fields from the catalog's
`docs/codex-config.example.toml` and reload changed entries when safe.
After a configuration check, verify the selected server's tool list and
both read-only calls in `verify`. Match the intended document, scene or
project. If a step fails, report the specific stage and preserve user work.
