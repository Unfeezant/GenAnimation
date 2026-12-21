<#
.SYNOPSIS
  Single unified runner for all GenAnimation pipelines (2.5D stickman, 2D mythology, Roblox 3D).

.DESCRIPTION
  Resolves shared runtimes once via shared\resolve_tools.ps1:
    - Python: GenAnimation\.venv\Scripts\python.exe (or -Python override / PATH)
    - FFmpeg & FFprobe: system binaries on PATH
    - Node.js / npm / npx: system binaries on PATH (for 2.5D Remotion & Roblox Three.js)

.EXAMPLE
  .\run.ps1 -Pipeline 2.5d -Stage all
  .\run.ps1 -Pipeline 2.5d -Stage render -Episode projects\stand_out_crowd\episode.json
  .\run.ps1 -Pipeline 2.5d -Stage studio

  .\run.ps1 -Pipeline 2d -CheckOnly
  .\run.ps1 -Pipeline 2d -VoiceBackend edge_hindi
  .\run.ps1 -Pipeline 2d -Dashboard

  .\run.ps1 -Pipeline roblox -Step prep
  .\run.ps1 -Pipeline roblox -Step stills -Timestamps "1 6 12 20 30 40 50 58"
  .\run.ps1 -Pipeline roblox -Step video -Out "out\episode.mp4"
#>

[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [ValidateSet('2.5d', 'stickman', '2d', 'roblox')]
  [string]$Pipeline,

  # Common
  [string]$Python = '',
  [string]$Episode = '',
  [string]$Out = '',

  # 2.5D (stickman) options
  [ValidateSet('all', 'check', 'typecheck', 'audio', 'render', 'studio')]
  [string]$Stage = 'all',

  # 2D (characters) options
  [ValidateSet('', 'indic_parler', 'edge_hindi')]
  [string]$VoiceBackend = '',
  [switch]$CheckOnly,
  [switch]$ListStyles,
  [switch]$Dashboard,

  # Roblox (3D) options
  [ValidateSet('voice', 'mouth', 'plan', 'world', 'prep', 'stills', 'video')]
  [string]$Step = 'prep',
  [string]$Timestamps = '1 6 12 20 30 40 50 58',
  [switch]$AllowNotes
)

$ErrorActionPreference = 'Stop'
$WorkspaceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $WorkspaceRoot 'shared\resolve_tools.ps1')

Refresh-SharedPath

switch ($Pipeline.ToLowerInvariant()) {
  { $_ -in @('2.5d', 'stickman') } {
    $PipelineRoot = Join-Path $WorkspaceRoot '2.5D(stickman)'
    $RemotionDir = Join-Path $PipelineRoot 'remotion'
    $ep = if ($Episode) { $Episode } else { 'projects\stand_out_crowd\episode.json' }
    $PyExe = Resolve-SharedPython -Override $Python -PipelineRoot $PipelineRoot
    Set-SharedPythonPath -PipelineRoot $PipelineRoot

    function Assert-RemotionDeps {
      if (-not (Test-Path (Join-Path $RemotionDir 'package.json'))) {
        throw "Remotion project missing: $RemotionDir\package.json"
      }
      if (-not (Test-Path (Join-Path $RemotionDir 'node_modules'))) {
        throw "Missing remotion\node_modules. Run once:`n  Set-Location `"$RemotionDir`"; npm ci"
      }
    }

    function Invoke-StickmanCheck {
      Write-Host '=== [2.5D] Stage 1: Environment Check ===' -ForegroundColor Cyan
      Write-Host "Python: $PyExe"
      $nodePath = Assert-SharedCommand -Name 'node' -Hint 'Install Node.js LTS (>= 20.19 / 22.13 / 24+).'
      $npmPath = Assert-SharedCommand -Name 'npm' -Hint 'Node.js includes npm.'
      Write-Host "Node: $(& $nodePath -v)"
      Write-Host "npm: $(& $npmPath -v)"
      Assert-SharedFFmpeg | Out-Null
      Assert-RemotionDeps
      Push-Location $PipelineRoot
      try {
        & $PyExe -m studio check
        if ($LASTEXITCODE -ne 0) { throw "studio check failed with exit code $LASTEXITCODE" }
      } finally { Pop-Location }
    }

    function Invoke-StickmanAudio {
      Write-Host '=== [2.5D] Stage 2: Procedural Audio Assets ===' -ForegroundColor Cyan
      & $PyExe -c "import numpy" 2>$null
      if ($LASTEXITCODE -ne 0) {
        throw "Python package 'numpy' is missing in $PyExe. Install it with: `"$PyExe`" -m pip install numpy"
      }
      Push-Location $PipelineRoot
      try {
        & $PyExe (Join-Path $PipelineRoot 'scripts\generate_audio_assets.py')
        if ($LASTEXITCODE -ne 0) { throw "Audio asset generation failed with exit code $LASTEXITCODE" }
      } finally { Pop-Location }
    }

    function Invoke-StickmanTypecheck {
      Write-Host '=== [2.5D] Stage 3: Remotion TypeScript Check ===' -ForegroundColor Cyan
      Assert-RemotionDeps
      $npxPath = Assert-SharedCommand -Name 'npx' -Hint 'Install Node.js.'
      Push-Location $RemotionDir
      try {
        & $npxPath tsc --noEmit
        if ($LASTEXITCODE -ne 0) { throw "TypeScript check failed with exit code $LASTEXITCODE" }
      } finally { Pop-Location }
    }

    function Invoke-StickmanRender {
      Write-Host '=== [2.5D] Stage 4: Render MP4 ===' -ForegroundColor Cyan
      Assert-RemotionDeps
      $epPath = if ([System.IO.Path]::IsPathRooted($ep)) { $ep } else { Join-Path $PipelineRoot $ep }
      if (-not (Test-Path $epPath)) { throw "Episode JSON not found: $epPath" }
      Push-Location $PipelineRoot
      try {
        $argsList = @('-m', 'studio', 'render-style', $epPath)
        if ($Out) { $argsList += @('--output', $Out) }
        & $PyExe @argsList
        if ($LASTEXITCODE -ne 0) { throw "studio render-style failed with exit code $LASTEXITCODE" }
      } finally { Pop-Location }
    }

    function Invoke-StickmanStudio {
      Write-Host '=== [2.5D] Remotion Studio Preview ===' -ForegroundColor Cyan
      Assert-RemotionDeps
      $npxPath = Assert-SharedCommand -Name 'npx' -Hint 'Install Node.js.'
      Push-Location $RemotionDir
      try { & $npxPath remotion studio } finally { Pop-Location }
    }

    switch ($Stage) {
      'check'     { Invoke-StickmanCheck }
      'audio'     { Invoke-StickmanAudio }
      'typecheck' { Invoke-StickmanTypecheck }
      'render'    {
        Start-SharedMonitor -PythonExe $PyExe
        Set-MonitorStatus -Flow 'p25d' -State 'running' -Tool 'Pipeline Launcher' -Task 'Starting 2.5D Stickman render' -Percent 5 -Active 'runps1,resolve' -Reset -PythonExe $PyExe
        Invoke-StickmanRender
      }
      'studio'    {
        Start-SharedMonitor -PythonExe $PyExe
        Set-MonitorStatus -Flow 'p25d' -State 'running' -Tool 'Vector Animator' -Task 'Opening Remotion Studio preview' -Percent 50 -Active 'p25_rem,node' -Done 'runps1,resolve' -Reset -PythonExe $PyExe
        Invoke-StickmanStudio
      }
      'all' {
        Start-SharedMonitor -PythonExe $PyExe
        Set-MonitorStatus -Flow 'p25d' -State 'running' -Tool 'Pipeline Launcher' -Task 'Starting 2.5D Stickman flow' -Percent 5 -Active 'runps1,resolve' -Reset -PythonExe $PyExe
        Invoke-StickmanCheck
        Set-MonitorStatus -Flow 'p25d' -State 'running' -Tool 'Core Utilities' -Task 'Environment check passed' -Percent 15 -Active 'core,venv' -Done 'runps1,resolve' -PythonExe $PyExe
        Invoke-StickmanTypecheck
        Set-MonitorStatus -Flow 'p25d' -State 'running' -Tool 'Audio & SFX Prep' -Task 'TypeScript check passed — preparing render' -Percent 25 -Active 'p25_shim,audioio' -Done 'runps1,resolve,core,venv' -PythonExe $PyExe
        Invoke-StickmanRender
      }
    }
    Write-Host 'Done.' -ForegroundColor Green
  }

  '2d' {
    $PipelineRoot = Join-Path $WorkspaceRoot '2D_characters'
    $ep = if ($Episode) { $Episode } else { 'projects\markandeya_kalantaka_demo\episode.json' }
    Set-SharedPythonPath -PipelineRoot $PipelineRoot

    Push-Location $PipelineRoot
    try {
      $dotEnv = Join-Path $PipelineRoot '.env'
      if (Test-Path $dotEnv) {
        Get-Content $dotEnv | ForEach-Object {
          if ($_ -match '^\s*([^#=]+)=(.*)$') {
            $k = $matches[1].Trim()
            $v = $matches[2].Trim().Trim('"').Trim("'")
            if ($k -and -not [System.Environment]::GetEnvironmentVariable($k)) {
              [System.Environment]::SetEnvironmentVariable($k, $v)
            }
          }
        }
      }
      if ($VoiceBackend) { $env:STUDIO_TTS_BACKEND = $VoiceBackend }

      $PyExe = Resolve-SharedPython -Override $Python -PipelineRoot $PipelineRoot
      Write-Host "[1/4] Using Python: $PyExe" -ForegroundColor Cyan

      & $PyExe -c "
import sys
if sys.version_info[:2] != (3, 12):
    raise SystemExit(f'Expected Python 3.12, got {sys.version.split()[0]}')
for mod in ('yaml', 'pydantic', 'PIL'):
    __import__(mod)
print('Python 3.12 & core dependencies OK')
"
      if ($LASTEXITCODE -ne 0) {
        throw "Missing Python dependencies. Run: $PyExe -m pip install -e `"$PipelineRoot`""
      }

      Assert-SharedFFmpeg | Out-Null
      Write-Host '[2/4] FFmpeg & FFprobe OK' -ForegroundColor Cyan

      if ($ListStyles) {
        & $PyExe -m studio list-styles
        exit $LASTEXITCODE
      }
      if ($Dashboard) {
        Write-Host '[3/4] Starting local dashboard at http://127.0.0.1:8765 ...' -ForegroundColor Green
        & $PyExe -m studio dashboard --host 127.0.0.1 --port 8765
        exit $LASTEXITCODE
      }
      if ($CheckOnly) {
        & $PyExe -m studio check
        exit $LASTEXITCODE
      }

      if (-not (Test-Path $ep)) { throw "Episode JSON not found: $ep" }

      $epData = Get-Content $ep -Raw | ConvertFrom-Json
      $envBackend = $env:STUDIO_TTS_BACKEND
      $usesParler = $false
      foreach ($sc in $epData.scenes) {
        $backend = if ($envBackend) { $envBackend } elseif ($sc.PSObject.Properties.Name -contains 'tts_backend') { $sc.tts_backend } else { 'indic_parler' }
        if ($backend -eq 'indic_parler') { $usesParler = $true }
      }

      if ($usesParler) {
        & $PyExe -c "
import torch, parler_tts, soundfile, transformers, accelerate
print(f'GPU TTS OK (torch {torch.__version__}, cuda={torch.cuda.is_available()})')
"
        if ($LASTEXITCODE -ne 0) {
          Write-Host "`n[VOICEOVER CHOICE] 'indic_parler' requires PyTorch + parler-tts (not installed in $PyExe)." -ForegroundColor Yellow
          Write-Host '  Option B (No GPU / No Token): Run .\run.ps1 -Pipeline 2d -VoiceBackend edge_hindi' -ForegroundColor Yellow
          throw 'Missing indic_parler dependencies.'
        }
        if (-not $env:HF_TOKEN) {
          throw "HF_TOKEN not found in .env for 'indic_parler'. Set HF_TOKEN or run with -VoiceBackend edge_hindi."
        }
      }

      $voiceLabel = if ($envBackend) { $envBackend } else { 'episode default' }
      Start-SharedMonitor -PythonExe $PyExe
      Set-MonitorStatus -Flow 'p2d' -State 'running' -Tool 'Pipeline Launcher' -Task "Starting 2D Mythology render ($ep)" -Percent 5 -Active 'runps1,resolve' -Reset -PythonExe $PyExe
      Write-Host "[3/4] Rendering $ep (voice=$voiceLabel) ..." -ForegroundColor Green
      & $PyExe -m studio render-style $ep
      if ($LASTEXITCODE -ne 0) {
        Set-MonitorStatus -Flow 'p2d' -State 'error' -Tool 'Puppet Animator' -Task "Render failed (exit $LASTEXITCODE)" -Percent 0 -Active 'p2d_ren' -PythonExe $PyExe
        exit $LASTEXITCODE
      }

      $epId = $epData.episode_id
      $outMp4 = Join-Path $PipelineRoot "projects\$epId\output\$epId.mp4"
      if (-not (Test-Path $outMp4)) { throw "Render finished but output MP4 missing: $outMp4" }

      Write-Host "[4/4] Verifying $outMp4 with ffprobe ..." -ForegroundColor Cyan
      & ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate,sample_rate,channels -of compact $outMp4
      if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
      Write-Host "DONE: $outMp4" -ForegroundColor Green
    } finally { Pop-Location }
  }

  'roblox' {
    $PipelineRoot = Join-Path $WorkspaceRoot 'Roblox_characters'
    $EngineDir = Join-Path $PipelineRoot 'engine'
    $outPath = if ($Out) { $Out } else { 'out\video.mp4' }
    $PyExe = Resolve-SharedPython -Override $Python -PipelineRoot $PipelineRoot
    $env:STUDIO_SHARED_PYTHON = $PyExe
    Assert-SharedFFmpeg | Out-Null

    function Require-NodeModules {
      if (-not (Test-Path (Join-Path $EngineDir 'node_modules'))) {
        throw "node_modules missing in $EngineDir. Run: cd `"$EngineDir`"; node setup.mjs; node fetch-models.mjs"
      }
    }

    function Invoke-RobloxPlan {
      $planArgs = @('plan-scene.mjs', 'story', '--force')
      if (-not $AllowNotes) { $planArgs += '--strict' }
      node @planArgs
      if ($LASTEXITCODE -ne 0) {
        if (-not $AllowNotes) {
          Write-Host '[CONTINUITY GATE] plan-scene.mjs --strict refused mismatches between narration, props, actions, or continuity.' -ForegroundColor Yellow
          Write-Host '  Fix the listed lines in engine\story.json (and verify ledger.txt), or re-run with -AllowNotes to bypass during drafts.' -ForegroundColor Yellow
        }
        Set-MonitorStatus -Flow 'roblox' -State 'error' -Tool '3D Scene Engine' -Task 'Strict continuity gate failed — fix story.json' -Percent 0 -Active 'rb_eng' -PythonExe $PyExe
        exit $LASTEXITCODE
      }
    }

    function Assert-RobloxProblemsClean {
      $problemsFile = Join-Path $EngineDir 'out\problems.txt'
      if (-not (Test-Path $problemsFile)) { return }
      $lines = @(Get-Content $problemsFile | Where-Object { $_.Trim() -ne '' })
      if ($lines.Count -gt 0) {
        Write-Host "`n[CONTINUITY GATE] Found $($lines.Count) frame/readability issue(s) in out\problems.txt:" -ForegroundColor Yellow
        $lines | ForEach-Object { Write-Host "  $_" -ForegroundColor Yellow }
        if (-not $AllowNotes) {
          Set-MonitorStatus -Flow 'roblox' -State 'error' -Tool '3D Scene Engine' -Task "$($lines.Count) issue(s) in out\problems.txt" -Percent 95 -Active 'rb_eng' -PythonExe $PyExe
          throw "Continuity gate blocked final pass ($($lines.Count) issue(s) in out\problems.txt). Fix affected lines with 'node render.mjs line <n>', or pass -AllowNotes for draft preview."
        }
      }
    }

    Push-Location $EngineDir
    try {
      switch ($Step) {
        'voice' {
          Start-SharedMonitor -PythonExe $PyExe
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool 'Pipeline Launcher' -Task 'Starting Roblox voiceover synthesis' -Percent 5 -Active 'runps1,resolve' -Reset -PythonExe $PyExe
          & $PyExe 'chatterbox_voice.py'
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        'mouth' {
          Require-NodeModules
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool 'Voice & Lip-Sync' -Task 'Building 30 fps lip-sync envelope' -Percent 35 -Active 'rb_voice,node' -Done 'runps1,resolve' -PythonExe $PyExe
          node mouth.mjs
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        'plan' {
          Require-NodeModules
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool '3D Scene Engine' -Task 'Planning shots & running strict continuity gate' -Percent 42 -Active 'rb_eng,node' -Done 'runps1,resolve,rb_voice,venv' -PythonExe $PyExe
          Invoke-RobloxPlan
        }
        'world' {
          Require-NodeModules
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool '3D Scene Engine' -Task 'Inspecting 3D room layouts & anchors' -Percent 48 -Active 'rb_eng,node' -Done 'runps1,resolve,rb_voice,venv' -PythonExe $PyExe
          node render.mjs world
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        'prep' {
          Start-SharedMonitor -PythonExe $PyExe
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool 'Pipeline Launcher' -Task 'Starting Roblox 3D prep pipeline' -Percent 5 -Active 'runps1,resolve' -Reset -PythonExe $PyExe
          & $PyExe 'chatterbox_voice.py'
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
          Require-NodeModules
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool 'Voice & Lip-Sync' -Task 'Building lip-sync envelope' -Percent 34 -Active 'rb_voice,node' -Done 'runps1,resolve,venv' -PythonExe $PyExe
          node mouth.mjs
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool '3D Scene Engine' -Task 'Planning scenes & running strict continuity gate' -Percent 40 -Active 'rb_eng,node' -Done 'runps1,resolve,venv,rb_voice' -PythonExe $PyExe
          Invoke-RobloxPlan
          node render.mjs world
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        'stills' {
          Start-SharedMonitor -PythonExe $PyExe
          Require-NodeModules
          $tsCsv = ($Timestamps -split '[\s,]+' | Where-Object { $_ -ne '' }) -join ','
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool '3D Scene Engine' -Task "Rendering QC stills ($tsCsv)" -Percent 52 -Active 'rb_eng,node' -Done 'runps1,resolve,rb_voice,venv' -Reset -PythonExe $PyExe
          node render.mjs stills $tsCsv --fresh
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        'video' {
          Start-SharedMonitor -PythonExe $PyExe
          Require-NodeModules
          Set-MonitorStatus -Flow 'roblox' -State 'running' -Tool '3D Scene Engine' -Task "Rendering Roblox 3D MP4 ($outPath)" -Percent 50 -Active 'rb_eng,node' -Done 'runps1,resolve,rb_voice,venv' -Reset -PythonExe $PyExe
          node render.mjs video --out $outPath
          if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
          Assert-RobloxProblemsClean
        }
      }
    } finally { Pop-Location }
  }
}
