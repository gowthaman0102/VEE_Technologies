$ErrorActionPreference = "SilentlyContinue"
$root = $PSScriptRoot
$venvPython = Join-Path $root ".venv\Scripts\python.exe"

Write-Host ""
Write-Host "AI Media Intelligence - Readiness Check" -ForegroundColor Cyan
Write-Host "======================================="
Write-Host ""

$allReady = $true

function Show-Result {
    param(
        [string]$Name,
        [bool]$Success,
        [string]$Detail
    )

    if ($Success) {
        Write-Host "[READY] " -NoNewline -ForegroundColor Green
        Write-Host "$Name - $Detail"
    }
    else {
        Write-Host "[FAIL]  " -NoNewline -ForegroundColor Red
        Write-Host "$Name - $Detail"
        $script:allReady = $false
    }
}

# PostgreSQL
$postgres = Test-NetConnection -ComputerName 127.0.0.1 -Port 5432 -WarningAction SilentlyContinue
Show-Result "PostgreSQL" ([bool]$postgres.TcpTestSucceeded) "127.0.0.1:5432"

# Redis (port + actual PING/PONG)
$redisListening = [bool](Get-NetTCPConnection -LocalPort 6379 -State Listen -ErrorAction SilentlyContinue)
$redisPong = $false
$memuraiCli = "C:\Program Files\Memurai\memurai-cli.exe"
if ($redisListening -and (Test-Path $memuraiCli)) {
    $redisPong = ((& $memuraiCli -h 127.0.0.1 -p 6379 ping 2>$null) -eq "PONG")
} elseif ($redisListening -and (Test-Path $venvPython)) {
    $redisPong = ((& $venvPython -c "import redis; c=redis.Redis(host='127.0.0.1', port=6379, socket_connect_timeout=2, socket_timeout=2); print('PONG' if c.ping() else '')" 2>$null) -eq "PONG")
}
Show-Result "Redis" ($redisListening -and $redisPong) "127.0.0.1:6379 (PING/PONG)"

# Ollama + Qwen2.5 7B
$ollamaReady = $false
$modelReady = $false
try {
    $response = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -Method Get -TimeoutSec 5
    $ollamaReady = $true
    $modelReady = @($response.models | Where-Object { $_.name -like "qwen2.5:7b*" }).Count -gt 0
}
catch {
    $ollamaReady = $false
}
Show-Result "Ollama" $ollamaReady "127.0.0.1:11434"
Show-Result "Qwen2.5 7B" $modelReady "Local LLM model"

# FastAPI liveness + full readiness
$apiLive = $false
$apiReady = $false
try {
    $live = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health" -UseBasicParsing -TimeoutSec 5
    $apiLive = ($live.StatusCode -eq 200)
} catch {}
try {
    $ready = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health/ready" -UseBasicParsing -TimeoutSec 5
    $overview = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/dashboard/overview" -UseBasicParsing -TimeoutSec 5
    $apiReady = ($ready.StatusCode -eq 200 -and $overview.StatusCode -eq 200)
} catch {}
Show-Result "FastAPI Liveness" $apiLive "http://127.0.0.1:8000/api/v1/health"
Show-Result "FastAPI Readiness" $apiReady "http://127.0.0.1:8000/api/v1/health/ready (DB + Redis + API)"

# Frontend
$frontendReady = $false
try {
    $frontend = Invoke-WebRequest -Uri "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 10
    $frontendReady = ($frontend.StatusCode -eq 200)
} catch {}
Show-Result "Dashboard" $frontendReady "http://127.0.0.1:3000"

# Celery Workers & Beat
$celeryProcesses = @(
    Get-CimInstance Win32_Process |
    Where-Object {
        $_.CommandLine -and
        $_.Name -in @("celery.exe", "python.exe", "pythonw.exe") -and
        $_.CommandLine -match [regex]::Escape($root) -and
        $_.CommandLine -match "celery" -and
        $_.CommandLine -match "app\.core\.celery_app"
    }
)

# The venv launcher and its child interpreter represent one logical process.
$celeryIds = @($celeryProcesses.ProcessId)
$instances = @($celeryProcesses | Where-Object { $_.ParentProcessId -notin $celeryIds })
foreach ($queueName in @("media-intelligence", "media-intelligence-backfill", "media-intelligence-recovery")) {
    $workers = @($instances | Where-Object {
        $_.CommandLine -match "\bworker\b" -and
        $_.CommandLine -match "(?:-Q\s*|,|--queue\s*)$queueName(?:,|\s|$)"
    })
    Show-Result "Celery Worker" ($workers.Count -eq 1) "$queueName queue ($($workers.Count) running)"
}

$beatProcesses = @($instances | Where-Object { $_.CommandLine -match "\bbeat\b" })
Show-Result "Celery Beat" ($beatProcesses.Count -eq 1) "scheduler ($($beatProcesses.Count) running)"

Write-Host ""
Write-Host "======================================="

if ($allReady) {
    Write-Host "SYSTEM READY FOR DEMO" -ForegroundColor Green
    exit 0
}
else {
    Write-Host "SYSTEM NOT FULLY READY" -ForegroundColor Red
    exit 1
}
