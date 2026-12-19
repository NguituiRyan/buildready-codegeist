# Loads FORGE_EMAIL and FORGE_API_TOKEN from the repo's .env (git-ignored) into this shell,
# so the Forge CLI works without `forge login`. Usage: . .\scripts\forge-env.ps1
$envFile = Join-Path $PSScriptRoot "..\.env"
if (-not (Test-Path $envFile)) { throw "No .env next to the repo root; copy .env.example and fill it in." }
Get-Content $envFile | Where-Object { $_ -match '^\s*([A-Z_]+)\s*=\s*(.*)$' } | ForEach-Object {
  Set-Item -Path ("Env:" + $Matches[1]) -Value $Matches[2].Trim()
}
Write-Host "Forge credentials loaded for $env:FORGE_EMAIL"
