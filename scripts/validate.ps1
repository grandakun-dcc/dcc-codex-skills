$ErrorActionPreference = 'Stop'
$validator = Join-Path $env:USERPROFILE '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
if (-not (Test-Path -LiteralPath $validator)) {
    throw "Codex skill validator not found: $validator"
}

$env:PYTHONUTF8 = '1'
Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot '..\skills') -Directory | ForEach-Object {
    python $validator $_.FullName
    if ($LASTEXITCODE -ne 0) {
        throw "Skill validation failed: $($_.Name)"
    }
}
