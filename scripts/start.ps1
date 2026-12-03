<#
.SYNOPSIS
    Start the TBM Splice Inspection server (FastAPI on uvicorn) and open the dashboard.

.DESCRIPTION
    All defaults come from config\settings.yaml. Parameters here only override them for
    this run (via TBM__* environment variables) - nothing is hard-coded.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Lan -Port 8080
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start.ps1 -Config config\site.yaml -Camera 1
#>
[CmdletBinding()]
param(
    [int]$Port,                 # override server.port
    [switch]$Lan,               # listen on 0.0.0.0 so phones/tablets on the same Wi-Fi can open the dashboard
    [string]$Config,            # alternative settings file
    [string]$Camera,            # override camera.source (index, video path, image folder)
    [ValidateSet("auto", "classical", "rfdetr")][string]$Localiser,
    [ValidateSet("auto", "none", "anomalib")][string]$Anomaly,
    [switch]$Cpu,               # force CPU inference
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$VenvPy = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPy)) {
    Write-Host "Environment not set up. Run first:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1" -ForegroundColor Red
    exit 1
}

# per-run overrides -> central config via environment
if ($Config)    { $env:TBM_CONFIG = (Resolve-Path $Config).Path }
if ($Port)      { $env:TBM__SERVER__PORT = "$Port" }
if ($Lan)       { $env:TBM__SERVER__HOST = "0.0.0.0" }
if ($Camera)    { $env:TBM__CAMERA__SOURCE = $Camera }
if ($Localiser) { $env:TBM__LOCALISER__BACKEND = $Localiser }
if ($Anomaly)   { $env:TBM__ANOMALY__BACKEND = $Anomaly }
if ($Cpu)       { $env:TBM__DEVICE__PREFER = "cpu" }

# resolve effective host/port from the config (single source of truth) and validate it
$cfg = & $VenvPy -c "from tbm.core.config import get_settings as g; s=g(); print(s.server.host, s.server.port)" 2>&1
if ($LASTEXITCODE -ne 0) { Write-Host "Invalid configuration:`n$cfg" -ForegroundColor Red; exit 1 }
$parts = "$cfg".Trim().Split(" ")
$BindHost = $parts[0]; $BindPort = [int]$parts[1]

# refuse to start twice on the same port
$busy = Get-NetTCPConnection -LocalPort $BindPort -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    Write-Host "Port $BindPort is already in use (PID $($busy[0].OwningProcess)). Use -Port <n> or stop that process." -ForegroundColor Red
    exit 1
}

$Url = "http://127.0.0.1:$BindPort/"
Write-Host "Starting TBM Splice Inspection on ${BindHost}:$BindPort" -ForegroundColor Cyan
if ($BindHost -eq "0.0.0.0") {
    $ips = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.IPAddress -notmatch "^(127|169\.254)\." } | Select-Object -ExpandProperty IPAddress
    foreach ($ip in $ips) { Write-Host "  LAN dashboard: http://${ip}:$BindPort/" -ForegroundColor Green }
}
Write-Host "  Dashboard: $Url   |   API docs: ${Url}docs   |   Ctrl+C to stop" -ForegroundColor Green

if (-not $NoBrowser) {
    # open the browser once the health endpoint answers (max ~60 s)
    Start-Job -ArgumentList $Url -ScriptBlock {
        param($u)
        for ($i = 0; $i -lt 120; $i++) {
            try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 ($u + "health") | Out-Null; Start-Process $u; break } catch { Start-Sleep -Milliseconds 500 }
        }
    } | Out-Null
}

& $VenvPy -m tbm.serve
exit $LASTEXITCODE
