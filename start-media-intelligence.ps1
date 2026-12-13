$root = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$activate = Join-Path $root ".venv\Scripts\Activate.ps1"

Write-Host ""
Write-Host "Starting AI Media Intelligence..." -ForegroundColor Cyan
Write-Host "================================="
Write-Host ""


function Test-Port {
    param(
        [int]$Port
    )

    return [bool](
        Get-NetTCPConnection `
            -LocalPort $Port `
            -State Listen `
            -ErrorAction SilentlyContinue
    )
}

function Get-ProjectProcessMatches {
    param(
        [string]$Pattern
    )

    return @(
        Get-CimInstance Win32_Process |
        Where-Object {
            $_.CommandLine -and
            $_.CommandLine -match $Pattern
        }
    )
}

function Stop-ProjectProcesses {
    param(
        [string]$Pattern,
        [string]$Label
    )

    $matches = Get-ProjectProcessMatches -Pattern $Pattern

    if ($matches.Count -eq 0) {
        return
    }

    Write-Host "Stopping stale $Label processes..." -ForegroundColor Yellow

    foreach ($process in $matches) {
        Write-Host ("Stopping PID {0}" -f $process.ProcessId)
        taskkill.exe /PID $process.ProcessId /T /F | Out-Null
    }
}

# Redis
if (-not (Test-Port 6379)) {
    Write-Host "Starting Redis..." -ForegroundColor Yellow

    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "cd '$root\redis'; .\redis-server.exe --bind 127.0.0.1 --port 6379"
    )

    Start-Sleep -Seconds 3
}
else {
    Write-Host "Redis already running." -ForegroundColor Green
}

# Ollama
if (-not (Test-Port 11434)) {
    Write-Host "Starting Ollama..." -ForegroundColor Yellow

    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-Command",
        "ollama serve"
    )

    Start-Sleep -Seconds 4
}
else {
    Write-Host "Ollama already running." -ForegroundColor Green
}

# FastAPI
$fastapiProcessPattern = "uvicorn.*app\.main:app"
$fastapiMatches = Get-ProjectProcessMatches -Pattern $fastapiProcessPattern

if (-not (Test-Port 8000)) {
    if ($fastapiMatches.Count -gt 0) {
        Stop-ProjectProcesses -Pattern $fastapiProcessPattern -Label "FastAPI"
    }

    Write-Host "Starting FastAPI..." -ForegroundColor Yellow

    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-Command",
        "& '$activate'; cd '$backend'; uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
    )

    Start-Sleep -Seconds 2
}
else {
    Write-Host "FastAPI already running." -ForegroundColor Green
}

# Separate solo workers keep archive extraction off the live queue.
foreach ($queueName in @("media-intelligence", "media-intelligence-backfill", "media-intelligence-recovery")) {
    $pattern = "celery.*app\.core\.celery_app.*\bworker\b.*-Q\s+$queueName(?:\s|,|$)"
    if ((Get-ProjectProcessMatches -Pattern $pattern).Count -eq 0) {
        Write-Host "Starting worker for $queueName" -ForegroundColor Yellow
        Start-Process powershell -WindowStyle Hidden -ArgumentList @(
            "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
            "& '$activate'; Set-Location '$backend'; celery -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo -n $queueName@%h -Q $queueName"
        )
        Start-Sleep -Seconds 2
    }
}

# Celery Beat
$celeryBeatPattern = "celery.*app\.core\.celery_app.*\bbeat\b"
$celeryBeat = Get-ProjectProcessMatches -Pattern $celeryBeatPattern

if ($celeryBeat.Count -eq 0) {
    Write-Host "Starting Celery Beat..." -ForegroundColor Yellow

    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-Command",
        "& '$activate'; cd '$backend'; celery -A app.core.celery_app:celery_app beat --loglevel=info"
    )

    Start-Sleep -Seconds 2
}
else {
    Write-Host "Celery Beat already running." -ForegroundColor Green
}

# Frontend
$frontendProcessPattern = "next.*(VEE_Technologies|\bfrontend\b)|npm.*run.*dev"
$frontendMatches = Get-ProjectProcessMatches -Pattern $frontendProcessPattern

if (-not (Test-Port 3000)) {
    if ($frontendMatches.Count -gt 0) {
        Stop-ProjectProcesses -Pattern $frontendProcessPattern -Label "dashboard"
    }

    Write-Host "Starting dashboard..." -ForegroundColor Yellow


    Start-Process powershell -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-Command",
        "cd '$frontend'; npm run dev -- --hostname 127.0.0.1"
    )

    Start-Sleep -Seconds 4
}
else {
    Write-Host "Dashboard already running." -ForegroundColor Green
}

Write-Host ""
Write-Host "Waiting for FastAPI and dashboard to become ready..." -ForegroundColor Cyan
Write-Host ""

$readinessDeadline = (Get-Date).AddSeconds(90)
$apiReady = $false
$dashboardReady = $false

while (
    (Get-Date) -lt $readinessDeadline -and
    (-not $apiReady -or -not $dashboardReady)
) {
    if (-not $apiReady) {
        try {
            $apiResponse = Invoke-WebRequest `
                -Uri "http://127.0.0.1:8000/api/v1/live/status" `
                -UseBasicParsing `
                -TimeoutSec 3
            $apiReady = $apiResponse.StatusCode -eq 200
        }
        catch {
            $apiReady = $false
        }
    }

    if (-not $dashboardReady) {
        try {
            $dashboardResponse = Invoke-WebRequest `
                -Uri "http://127.0.0.1:3000" `
                -UseBasicParsing `
                -TimeoutSec 3
            $dashboardReady = $dashboardResponse.StatusCode -eq 200
        }
        catch {
            $dashboardReady = $false
        }
    }

    if (-not $apiReady -or -not $dashboardReady) {
        Start-Sleep -Seconds 2
    }
}

Write-Host "Running readiness check..." -ForegroundColor Cyan
Write-Host ""

& "$root\check-media-intelligence.ps1"

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Triggering ingestion gap catch-up..." -ForegroundColor Cyan
    try {
        Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/ingestion/catch-up" -ContentType "application/json" -Body "{}" -TimeoutSec 5 | Out-Null
    }
    catch {
        Write-Host "Catch-up trigger skipped (backend startup will enqueue automatically): $($_.Exception.Message)" -ForegroundColor DarkYellow
    }

    Write-Host ""
    Write-Host "Opening dashboard..." -ForegroundColor Green

    Start-Process "http://localhost:3000"
}
else {
    Write-Host ""
    Write-Host "Dashboard was not opened because the system is not fully ready." -ForegroundColor Red
}
