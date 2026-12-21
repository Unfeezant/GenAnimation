<#
.SYNOPSIS
  Single shared tool resolver for all GenAnimation pipelines (2.5D, 2D, Roblox).
  Dot-source from any pipeline's run.ps1:
    . (Join-Path (Split-Path -Parent $PipelineRoot) 'shared\resolve_tools.ps1')
#>

$script:GenAnimationRoot = Split-Path -Parent $PSScriptRoot
$script:SharedDir = $PSScriptRoot

function Refresh-SharedPath {
  $env:Path = [System.Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [System.Environment]::GetEnvironmentVariable('Path', 'User')
}

function Resolve-SharedPython {
  param(
    [string]$Override = '',
    [string]$PipelineRoot = ''
  )
  if ($Override) {
    if (-not (Test-Path $Override)) { throw "Specified -Python path not found: $Override" }
    return (Resolve-Path $Override).Path
  }

  $candidates = @(
    (Join-Path $script:GenAnimationRoot '.venv\Scripts\python.exe')
  )
  if ($PipelineRoot) {
    $candidates += (Join-Path $PipelineRoot '.venv\Scripts\python.exe')
  }
  foreach ($c in $candidates) {
    if (Test-Path $c) { return (Resolve-Path $c).Path }
  }

  $cmd = Get-Command python -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }

  throw "Python not found. Create the shared venv at '$script:GenAnimationRoot\.venv' or pass -Python <path>."
}

function Assert-SharedCommand {
  param(
    [string]$Name,
    [string]$Hint = ''
  )
  $cmd = Get-Command $Name -ErrorAction SilentlyContinue
  if (-not $cmd) {
    $msg = "Required shared tool '$Name' was not found on PATH."
    if ($Hint) { $msg += " $Hint" }
    throw $msg
  }
  return $cmd.Source
}

function Assert-SharedFFmpeg {
  $ffmpeg = Assert-SharedCommand -Name 'ffmpeg' -Hint 'Install FFmpeg (winget install Gyan.FFmpeg) and restart terminal.'
  $ffprobe = Assert-SharedCommand -Name 'ffprobe' -Hint 'FFprobe ships with Gyan.FFmpeg.'
  return @{ ffmpeg = $ffmpeg; ffprobe = $ffprobe }
}

function Set-SharedPythonPath {
  param([string]$PipelineRoot = '')
  $parts = @()
  if ($PipelineRoot) {
    $srcDir = Join-Path $PipelineRoot 'src'
    if (Test-Path $srcDir) { $parts += $srcDir }
  }
  $parts += $script:SharedDir
  if ($env:PYTHONPATH) { $parts += $env:PYTHONPATH }
  $env:PYTHONPATH = ($parts | Select-Object -Unique) -join ';'
}

function Start-SharedMonitor {
  param(
    [int]$Port = 8787,
    [string]$PythonExe = '',
    [switch]$NoOpen
  )
  $serverScript = Join-Path $script:SharedDir 'monitor\server.py'
  if (-not (Test-Path $serverScript)) { return }
  $listening = $false
  try {
    $client = New-Object System.Net.Sockets.TcpClient
    $ar = $client.BeginConnect('127.0.0.1', $Port, $null, $null)
    if ($ar.AsyncWaitHandle.WaitOne(200, $false)) {
      $client.EndConnect($ar)
      $listening = $true
    }
    $client.Close()
  } catch { $listening = $false }

  if (-not $listening) {
    $py = if ($PythonExe) { $PythonExe } else { Resolve-SharedPython }
    $argList = @($serverScript, '--port', "$Port")
    if (-not $NoOpen) { $argList += '--open' }
    Start-Process -FilePath $py -ArgumentList $argList -WindowStyle Hidden | Out-Null
    Start-Sleep -Milliseconds 350
  } elseif (-not $NoOpen) {
    try { Start-Process "http://127.0.0.1:$Port" | Out-Null } catch {}
  }
}

function Set-MonitorStatus {
  param(
    [string]$Flow = 'all',
    [string]$State = 'running',
    [string]$Tool = '',
    [string]$Task = '',
    [double]$Percent = 0,
    [string]$Active = '',
    [string]$Done = '',
    [string]$Detail = '',
    [string]$PythonExe = '',
    [switch]$Reset
  )
  $statusScript = Join-Path $script:SharedDir 'monitor\status.py'
  if (-not (Test-Path $statusScript)) { return }
  try {
    $py = if ($PythonExe) { $PythonExe } else { Resolve-SharedPython }
    $argsList = @($statusScript, '--flow', $Flow, '--state', $State, '--tool', $Tool, '--task', $Task, '--percent', "$Percent", '--active', $Active, '--done', $Done, '--detail', $Detail)
    if ($Reset) { $argsList += '--reset' }
    & $py @argsList 2>$null | Out-Null
  } catch {}
}
