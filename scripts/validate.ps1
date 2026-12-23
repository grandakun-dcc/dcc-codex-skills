$ErrorActionPreference = 'Stop'
$validator = Join-Path $env:USERPROFILE '.codex\skills\.system\skill-creator\scripts\quick_validate.py'
if (-not (Test-Path -LiteralPath $validator)) {
    throw "Codex skill validator not found: $validator"
}

$env:PYTHONUTF8 = '1'
$entries = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot '..\skills') -Recurse -File -Filter 'SKILL.md')
if ($entries.Count -eq 0) { throw 'No installed entries found' }
foreach ($entry in $entries) {
    python -B -X utf8 $validator $entry.DirectoryName
    if ($LASTEXITCODE -ne 0) { throw "Skill validation failed: $($entry.DirectoryName)" }
}
