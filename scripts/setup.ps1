<#
.SYNOPSIS
    One-command setup of the TBM Splice Inspection system on a Windows laptop.

.DESCRIPTION
    1. Finds Python 3.11 (optionally installs it with winget: -InstallPython)
    2. Creates/repairs the virtual environment in .venv
    3. Detects an NVIDIA GPU and installs the matching PyTorch build (CUDA or CPU)
    4. Installs the pinned dependency set (requirements.lock.txt) + this project
    5. Creates runtime folders, generates a small synthetic demo set (unless -SkipData)
    6. Trains the PatchCore anomaly model if missing (unless -SkipTrain)
    7. Runs the environment check and the test-suite (unless -SkipTests)

    Safe to re-run: it only installs what is missing. Use -Force for a clean venv.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Cpu -SkipTests
#>
[CmdletBinding()]
param(
    [switch]$Force,          # delete and recreate .venv
    [switch]$Cpu,            # force CPU-only PyTorch even if a GPU exists
    [switch]$InstallPython,  # install Python 3.11 with winget if missing
    [switch]$SkipTests,
    [switch]$SkipData,
    [switch]$SkipTrain       # do not train the anomaly model (PatchCore) when it is missing
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$env:PYTHONWARNINGS = "ignore"   # keep library deprecation warnings out of the setup output

# ---- Versions (single place to bump) -----------------------------------------
$PY_VERSION      = "3.11"
$TORCH_VERSION   = "2.14.1"
$TV_VERSION      = "0.29.1"
$TORCH_CUDA_TAG  = "cu126"     # needs NVIDIA driver supporting CUDA >= 12.6
$TORCH_CUDA_URL  = "https://download.pytorch.org/whl/$TORCH_CUDA_TAG"
$TORCH_CPU_URL   = "https://download.pytorch.org/whl/cpu"

$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Venv   = Join-Path $Root ".venv"
$VenvPy = Join-Path $Venv "Scripts\python.exe"
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir "setup.log"

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan; Add-Content $LogFile "[$(Get-Date -Format s)] $msg" }
function Ok($msg)   { Write-Host "    OK  $msg" -ForegroundColor Green }
function Warn($msg) { Write-Host "    !!  $msg" -ForegroundColor Yellow; Add-Content $LogFile "WARN $msg" }
function Fail($msg) { Write-Host "    XX  $msg" -ForegroundColor Red; Add-Content $LogFile "FAIL $msg"; exit 1 }

function Invoke-Checked([string]$exe, [string[]]$arguments, [string]$what) {
    & $exe @arguments 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null
    if ($LASTEXITCODE -ne 0) { Fail "$what failed (exit $LASTEXITCODE). See $LogFile" }
}

function Find-Python {
    $cands = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        try { $p = (& py "-$PY_VERSION" -c "import sys;print(sys.executable)" 2>$null); if ($LASTEXITCODE -eq 0 -and $p) { $cands += $p.Trim() } } catch {}
    }
    foreach ($name in @("python3.11", "python")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) { $cands += $cmd.Source }
    }
    $cands += @("$env:LOCALAPPDATA\Programs\Python\Python311\python.exe", "C:\Program Files\Python311\python.exe")
    foreach ($c in $cands | Select-Object -Unique) {
        if (-not (Test-Path $c)) { continue }
        $v = & $c -c "import sys;print('%d.%d'%sys.version_info[:2])" 2>$null
        if ($v -eq $PY_VERSION) { return $c }
    }
    return $null
}

Write-Host "TBM Splice Inspection - setup" -ForegroundColor White
Write-Host "Project: $Root"

# ---- 1. Python ---------------------------------------------------------------
Step "Locating Python $PY_VERSION"
$Py = Find-Python
if (-not $Py) {
    if ($InstallPython) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Fail "winget not available; install Python $PY_VERSION from https://www.python.org/downloads/ and re-run" }
        Step "Installing Python $PY_VERSION with winget"
        winget install --id Python.Python.3.11 -e --silent --accept-package-agreements --accept-source-agreements | Out-Null
        $Py = Find-Python
    }
    if (-not $Py) { Fail "Python $PY_VERSION not found. Re-run with -InstallPython, or install it from https://www.python.org/downloads/" }
}
Ok $Py

# ---- 2. venv -----------------------------------------------------------------
Step "Virtual environment (.venv)"
if ($Force -and (Test-Path $Venv)) { Remove-Item -Recurse -Force $Venv; Ok "removed old .venv" }
if (Test-Path $VenvPy) {
    $vv = & $VenvPy -c "import sys;print('%d.%d'%sys.version_info[:2])" 2>$null
    if ($vv -ne $PY_VERSION) { Warn ".venv uses Python $vv - recreating"; Remove-Item -Recurse -Force $Venv }
}
if (-not (Test-Path $VenvPy)) { Invoke-Checked $Py @("-m", "venv", $Venv) "venv creation"; Ok "created" } else { Ok "exists" }
Invoke-Checked $VenvPy @("-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel", "-q") "pip upgrade"

# ---- 3. PyTorch (GPU if possible) --------------------------------------------
Step "Compute device"
$UseCuda = $false
if (-not $Cpu) {
    $gpu = $null
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($smi) {
        # capture ALL output first: truncating the pipeline (Select -First) kills nvidia-smi early
        $lines = @(& $smi.Source --query-gpu=name,driver_version --format=csv,noheader 2>$null)
        if ($LASTEXITCODE -eq 0 -and $lines.Count -gt 0 -and $lines[0]) { $gpu = "$($lines[0])".Trim() }
    }
    if (-not $gpu) {
        # fallback: ask Windows which display adapters are installed
        $nv = Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "NVIDIA" } | Select-Object -First 1
        if ($nv) { $gpu = "$($nv.Name) (driver $($nv.DriverVersion))" }
    }
    if ($gpu) { $UseCuda = $true; Ok "NVIDIA GPU: $gpu" }
}
if (-not $UseCuda) { Warn "No usable NVIDIA GPU (or -Cpu given) - installing CPU build (slower, still works)" }

$want = if ($UseCuda) { "$TORCH_VERSION+$TORCH_CUDA_TAG" } else { "$TORCH_VERSION+cpu" }
$have = & $VenvPy -c "import torch;print(torch.__version__)" 2>$null
if ($have -eq $want) {
    Ok "torch $have already installed"
} else {
    Step "Installing PyTorch $want"
    $url = if ($UseCuda) { $TORCH_CUDA_URL } else { $TORCH_CPU_URL }
    Invoke-Checked $VenvPy @("-m", "pip", "install", "-q", "torch==$TORCH_VERSION", "torchvision==$TV_VERSION", "--index-url", $url) "PyTorch install"
    Ok "torch $want"
}

# ---- 4. Dependencies + project -----------------------------------------------
Step "Installing pinned dependencies (requirements.lock.txt)"
# --no-deps: the lock file is a complete pinned set, so pip must not re-resolve (and swap) torch
Invoke-Checked $VenvPy @("-m", "pip", "install", "-q", "--no-deps", "-r", (Join-Path $Root "requirements.lock.txt")) "dependency install"
Invoke-Checked $VenvPy @("-m", "pip", "install", "-q", "--no-deps", "-e", $Root) "project install"
# guard: some packages can pull a CPU torch - re-assert the intended build
$have = & $VenvPy -c "import torch;print(torch.__version__)" 2>$null
if ($have -ne $want) {
    Warn "torch changed to $have - restoring $want"
    $url = if ($UseCuda) { $TORCH_CUDA_URL } else { $TORCH_CPU_URL }
    Invoke-Checked $VenvPy @("-m", "pip", "install", "-q", "--force-reinstall", "--no-deps", "torch==$TORCH_VERSION", "torchvision==$TV_VERSION", "--index-url", $url) "PyTorch restore"
}
& $VenvPy -m pip check 2>&1 | Tee-Object -FilePath $LogFile -Append | Out-Null
if ($LASTEXITCODE -ne 0) { Warn "pip check reported dependency conflicts - see $LogFile" }
Ok "dependencies installed"

# ---- 5. Folders + demo data --------------------------------------------------
Step "Runtime folders"
foreach ($d in @("data", "data\meta", "models", "runs", "logs", "reports")) { New-Item -ItemType Directory -Force -Path (Join-Path $Root $d) | Out-Null }
Ok "created"

if (-not $SkipData) {
    $synth = Join-Path $Root "data\synthetic\coco\test"
    if (-not (Test-Path $synth)) {
        Step "Generating a small synthetic demo set"
        Invoke-Checked $VenvPy @((Join-Path $Root "scripts\generate_synthetic.py"), "--n", "300") "synthetic data"
        Ok "data\synthetic"
    } else { Ok "synthetic demo set already present" }
}

# ---- 5b. Anomaly model (PatchCore, ~30 s on GPU, a few minutes on CPU) ---------
if (-not $SkipTrain -and -not $SkipData) {
    $weights = Join-Path $Root "models\anomaly\patchcore.pt"
    if (-not (Test-Path $weights)) {
        Step "Training the anomaly model (PatchCore) on the synthetic GOOD splices"
        $env:TBM__LOGGING__LEVEL = "WARNING"
        Invoke-Checked $VenvPy @((Join-Path $Root "scripts\train_anomaly.py"), "--model", "patchcore") "anomaly training"
        Remove-Item Env:\TBM__LOGGING__LEVEL
        Ok "models\anomaly\patchcore.pt"
    } else { Ok "anomaly model already trained" }
}

# ---- 6. Checks ---------------------------------------------------------------
Step "Environment check"
& $VenvPy (Join-Path $Root "scripts\check_env.py")
if ($LASTEXITCODE -ne 0) { Fail "environment check failed" }

if (-not $SkipTests) {
    Step "Running tests"
    & $VenvPy -m pytest -q -p no:cacheprovider 2>&1 | Tee-Object -FilePath $LogFile -Append | Select-Object -Last 3
    if ($LASTEXITCODE -ne 0) { Fail "tests failed - see $LogFile" }
    Ok "tests passed"
}

Write-Host "`nSetup complete. Start the system with:" -ForegroundColor Green
Write-Host "    powershell -ExecutionPolicy Bypass -File scripts\start.ps1" -ForegroundColor White
