<#
.SYNOPSIS
  One-time setup for the GenAnimation ephemeral local GPU runner.
  Saves server URL + user API key to ~\.genanim\config.json, checks required
  system tools, and prepares a tools-only Python venv (public packages only).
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

# Create a persistent tools-only Python venv (contains zero private code or templates)
$toolsRoot = Join-Path $env:LOCALAPPDATA 'GenAnimation'
$venvDir = Join-Path $toolsRoot 'venv'
$venvPy = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path $venvPy)) {
  Write-Host "`nCreating shared tools-only Python environment at $venvDir ..." -ForegroundColor Cyan
  New-Item -ItemType Directory -Path $toolsRoot -Force | Out-Null
  python -m venv $venvDir
  if ($LASTEXITCODE -ne 0) { throw "Failed to create venv at $venvDir" }
}

Write-Host "Installing public runtime packages (PyYAML, pydantic, Pillow, edge-tts, numpy) ..." -ForegroundColor Cyan
& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install --quiet "PyYAML>=6.0.1" "pydantic>=2.7.0" "Pillow>=10.3.0" "edge-tts>=6.1.0" "numpy>=1.26.4"
if ($LASTEXITCODE -ne 0) { throw "Failed to install public Python runtime packages." }

Write-Host "`nLocal GPU runner is ready (zero private repo files stored locally)." -ForegroundColor Green
