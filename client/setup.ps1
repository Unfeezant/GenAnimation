<#
.SYNOPSIS
  One-time setup for the GenAnimation ephemeral local GPU runner.
  Saves server URL + user API key to ~\.genanim\config.json and checks required local tools.
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [string]$ServerUrl,

  [Parameter(Mandatory = $true)]
  [string]$ApiKey
)

$ErrorActionPreference = 'Stop'
$configDir = Join-Path $HOME '.genanim'
$configFile = Join-Path $configDir 'config.json'

if (-not (Test-Path $configDir)) {
  New-Item -ItemType Directory -Path $configDir -Force | Out-Null
}

$cfg = [ordered]@{
  server_url = $ServerUrl.TrimEnd('/')
  api_key    = $ApiKey
}
$cfg | ConvertTo-Json | Set-Content -Path $configFile -Encoding UTF8
Write-Host "Saved config to $configFile" -ForegroundColor Green

$runner = Join-Path $PSScriptRoot 'runner.py'
python $runner check
if ($LASTEXITCODE -ne 0) {
  Write-Host "`nInstall any MISSING tools above (Python 3.12, FFmpeg via 'winget install Gyan.FFmpeg', Node.js LTS) and re-run check." -ForegroundColor Yellow
  exit $LASTEXITCODE
}

Write-Host "`nLocal GPU runner is ready." -ForegroundColor Green
