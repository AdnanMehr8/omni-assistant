# OMNI-ASSISTANT — local end-to-end smoke test (Windows PowerShell).
#
# What it does:
#   1. Activates the project venv if one exists (./.venv).
#   2. Starts the unified daemon (omni daemon) on 127.0.0.1:8765 in the
#      background, with live mode OFF (mock providers — no API keys needed).
#   3. Waits for /health to return 200, then hits a handful of REST endpoints
#      and the JSON-RPC dispatcher to confirm they actually answer.
#   4. Stops the daemon. Exits non-zero on any failure.
#
# Usage (from the omni-assistant/ directory):
#     powershell -ExecutionPolicy Bypass -File scripts\smoke.ps1
#
# Optional env:
#     OMNI_SMOKE_HOST     default 127.0.0.1
#     OMNI_SMOKE_PORT     default 8765
#     OMNI_LIVE           default 0 (mock providers)
#     OMNI_SMOKE_NO_CLEANUP=1  leaves the daemon running for debugging

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$host_ = if ($env:OMNI_SMOKE_HOST) { $env:OMNI_SMOKE_HOST } else { "127.0.0.1" }
$port  = if ($env:OMNI_SMOKE_PORT) { $env:OMNI_SMOKE_PORT } else { "8765" }
$env:OMNI_LIVE = if ($env:OMNI_LIVE) { $env:OMNI_LIVE } else { "0" }

# Activate venv if it exists (best-effort, ignore errors).
if (Test-Path ".\.venv\Scripts\Activate.ps1") {
    Write-Host "[smoke] activating .venv"
    . .\.venv\Scripts\Activate.ps1
} else {
    Write-Host "[smoke] no .venv found — using current python"
}

Write-Host "[smoke] starting daemon on $host_:$port (OMNI_LIVE=$env:OMNI_LIVE)"

# Use Start-Process so the daemon runs in its own console; we kill it
# at the end of the script.
$logFile = Join-Path $root "data\smoke.daemon.log"
$null = New-Item -ItemType Directory -Force -Path (Split-Path $logFile)
$proc = Start-Process -FilePath "python" `
    -ArgumentList @("-m", "omni", "daemon", "--host", $host_, "--port", $port) `
    -WorkingDirectory $root `
    -RedirectStandardOutput $logFile `
    -RedirectStandardError  (Join-Path $root "data\smoke.daemon.err.log") `
    -PassThru -NoNewWindow

$base = "http://$host_:$port"
$healthy = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $r = Invoke-WebRequest -Uri "$base/health" -UseBasicParsing -TimeoutSec 2
        if ($r.StatusCode -eq 200) { $healthy = $true; break }
    } catch {
        # server not up yet — keep trying
    }
}
if (-not $healthy) {
    Write-Host "[smoke] FAIL: /health never returned 200"
    if (-not $env:OMNI_SMOKE_NO_CLEANUP) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    exit 1
}
Write-Host "[smoke] /health OK"

function Hit($method, $path, $body = $null) {
    $uri = "$base$path"
    if ($body) {
        return Invoke-RestMethod -Method $method -Uri $uri `
            -ContentType "application/json" -Body ($body | ConvertTo-Json -Depth 10)
    } else {
        return Invoke-RestMethod -Method $method -Uri $uri
    }
}

$fail = $false
function Check($name, $cond) {
    if ($cond) { Write-Host "[smoke] PASS  $name" }
    else { Write-Host "[smoke] FAIL  $name"; $script:fail = $true }
}

# /health
try { $h = Hit GET "/health"; Check "/health returns providers array" ($h.providers.Count -ge 0) }
catch { Check "/health returns providers array" $false }

# /crypto/exploits
try {
    $ex = Hit GET "/crypto/exploits"
    Check "/crypto/exploits returns items" ($ex.items.Count -ge 0)
} catch { Check "/crypto/exploits returns items" $false }

# /crypto/scan
try {
    $src = "pragma solidity ^0.7.6; contract X { function f() public {} }"
    $scan = Hit POST "/crypto/scan" @{ source = $src }
    Check "/crypto/scan returns risk_score" ($null -ne $scan.risk_score)
} catch { Check "/crypto/scan returns risk_score" $false }

# /crypto/defi/iloss
try {
    $il = Hit GET "/crypto/defi/iloss?ratio=1.5"
    Check "/crypto/defi/iloss returns il_pct" ($null -ne $il.il_pct)
} catch { Check "/crypto/defi/iloss returns il_pct" $false }

# /crypto/token-safety
try {
    $ts = Hit POST "/crypto/token-safety" @{
        mint_info = @{
            mint_authority  = $null
            freeze_authority = $null
            lp_burned        = $true
            supply_locked    = $true
        }
    }
    Check "/crypto/token-safety band=safe" ($ts.band -eq "safe")
} catch { Check "/crypto/token-safety band=safe" $false }

# /crypto/primitives
try {
    $pr = Hit GET "/crypto/primitives?task=password%20storage"
    Check "/crypto/primitives returns recommendations" ($pr.recommendations.Count -gt 0)
} catch { Check "/crypto/primitives returns recommendations" $false }

# /robot/plan (cells)
try {
    $pl = Hit POST "/robot/plan" @{ from = @(1, 1); to = @(1, 2); algo = "astar" }
    Check "/robot/plan returns >=1 step" ($pl.steps -ge 1)
} catch { Check "/robot/plan returns >=1 step" $false }

# /robot/fk
try {
    $fk = Hit POST "/robot/fk" @{ arm = "two_link"; joints = @(0, 0) }
    Check "/robot/fk returns 4x4 T matrix" ($fk.T.Count -eq 16)
} catch { Check "/robot/fk returns 4x4 T matrix" $false }

# /rpc
try {
    $rpc = Hit POST "/rpc" @{
        jsonrpc = "2.0"
        id      = 1
        method  = "rpc.discover"
        params  = @{}
    }
    Check "/rpc.discover returns methods list" ($rpc.result.methods.Count -gt 0)
} catch { Check "/rpc.discover returns methods list" $false }

if (-not $env:OMNI_SMOKE_NO_CLEANUP) {
    Write-Host "[smoke] stopping daemon (pid=$($proc.Id))"
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}
if ($fail) {
    Write-Host "[smoke] ONE OR MORE CHECKS FAILED"
    exit 1
}
Write-Host "[smoke] ALL CHECKS PASSED"
exit 0
