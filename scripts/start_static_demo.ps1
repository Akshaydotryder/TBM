<#
.SYNOPSIS
    Build (if needed) and serve the static TBM demo page (scripted detections + time-synced alerts).

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start_static_demo.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\start_static_demo.ps1 -Rebuild -Port 8091 -Lan
#>
[CmdletBinding()]
param(
    [switch]$Rebuild,     # re-render all clips from config\static_demo.yaml
    [int]$Port = 0,       # default: server.port in config\static_demo.yaml
    [switch]$Lan,         # listen on all interfaces (phones on the same Wi-Fi)
    [switch]$NoBrowser
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { Write-Host "Run scripts\setup.ps1 first (.venv missing)" -ForegroundColor Red; exit 1 }
$env:PYTHONWARNINGS = "ignore"

$cfg = & $Py -c "import yaml;c=yaml.safe_load(open('config/static_demo.yaml',encoding='utf-8'));print(c['server']['host'],c['server']['port'])"
$cfgHost, $cfgPort = $cfg.Trim().Split(" ")
if ($Port -eq 0) { $Port = [int]$cfgPort }
$BindHost = if ($Lan) { "0.0.0.0" } else { $cfgHost }

$data = Join-Path $Root "demo_static\media\demo_data.js"
if ($Rebuild -or -not (Test-Path $data)) {
    Write-Host "==> Rendering annotated clips (config\static_demo.yaml)" -ForegroundColor Cyan
    & $Py (Join-Path $Root "scripts\build_static_demo.py")
    if ($LASTEXITCODE -ne 0) { Write-Host "Build failed" -ForegroundColor Red; exit 1 }
}

if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
    Write-Host "Port $Port is in use - pass -Port <other>" -ForegroundColor Red; exit 1
}
$url = "http://127.0.0.1:$Port/"
Write-Host "==> Static demo: $url" -ForegroundColor Green
if ($Lan) {
    Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169)\.' } |
        ForEach-Object { Write-Host "    phone/LAN: http://$($_.IPAddress):$Port/" }
}
if (-not $NoBrowser) { Start-Job -ScriptBlock { param($u) Start-Sleep 2; Start-Process $u } -ArgumentList $url | Out-Null }
& $Py -m http.server $Port --bind $BindHost --directory (Join-Path $Root "demo_static")
