param(
    [switch]$Restart,
    [switch]$NoBrowser,
    [switch]$ProductionFrontend
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$activate = Join-Path $root ".venv\Scripts\Activate.ps1"
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$envFile = Join-Path $root ".env"

Write-Host ""
Write-Host "Starting AI Media Intelligence (NOVA COPS)..." -ForegroundColor Cyan
Write-Host "============================================="
Write-Host ""

function Get-DotEnvValue {
    param([string]$Key, [string]$Default = "")
    if (-not (Test-Path $envFile)) { return $Default }
    foreach ($line in Get-Content $envFile) {
        if ($line -match "^\s*$Key\s*=\s*(.*)$") {
            return $Matches[1].Trim().Trim('"').Trim("'")
        }
    }
    return $Default
}

function Test-Port {
    param([int]$Port)
    return [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Get-PortOwners {
    param([int]$Port)
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) { return @() }
    $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
    return @(foreach ($procId in $pids) {
        Get-CimInstance Win32_Process -Filter "ProcessId=$procId" -ErrorAction SilentlyContinue
    })
}

function Test-RedisPing {
    $memuraiCli = "C:\Program Files\Memurai\memurai-cli.exe"
    if (Test-Path $memuraiCli) {
        $pong = (& $memuraiCli -h 127.0.0.1 -p 6379 ping 2>$null)
        if ($pong -eq "PONG") { return $true }
    }
    if (Test-Path $venvPython) {
        $pyOut = (& $venvPython -c "import redis; c=redis.Redis(host='127.0.0.1', port=6379, socket_connect_timeout=2, socket_timeout=2); print('PONG' if c.ping() else '')" 2>$null)
        if ($pyOut -eq "PONG") { return $true }
    }
    return $false
}

function Get-ProjectProcessMatches {
    param([string]$Pattern)
    return @(
        Get-CimInstance Win32_Process |
        Where-Object {
            $_.Name -in @("python.exe", "pythonw.exe", "uvicorn.exe", "celery.exe", "node.exe") -and
            $_.CommandLine -match [regex]::Escape($root) -and $_.CommandLine -match $Pattern
        }
    )
}

function Wait-UntilReady {
    param(
        [string]$Label,
        [scriptblock]$Check,
        [int]$TimeoutSeconds = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            if (& $Check) {
                Write-Host "[READY] $Label" -ForegroundColor Green
                return $true
            }
        }
        catch {
            # Continue waiting until deadline
        }
        Start-Sleep -Milliseconds 750
    }
    Write-Host "[FAIL]  $Label did not become ready within ${TimeoutSeconds}s." -ForegroundColor Red
    return $false
}

# Pre-flight dependency checks
if (-not (Test-Path $venvPython)) {
    Write-Host "[ERROR] Python virtual environment not found at $venvPython" -ForegroundColor Red
    exit 1
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] npm not found on PATH." -ForegroundColor Red
    exit 1
}

if ($Restart) {
    Write-Host "Stopping existing application processes for clean restart..." -ForegroundColor Yellow
    & (Join-Path $root "stop-media-intelligence.ps1")
}

$appEnv = Get-DotEnvValue -Key "APP_ENV" -Default "development"
if (-not $appEnv) { $appEnv = "development" }

# 1. PostgreSQL (must be running; never replace or reset existing database)
$pgReady = Test-Port 5432
if (-not $pgReady) {
    $pgService = Get-Service -Name "postgresql*" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pgService -and $pgService.Status -ne "Running") {
        Write-Host "Starting PostgreSQL service ($($pgService.Name))..." -ForegroundColor Yellow
        try {
            Start-Service -Name $pgService.Name -ErrorAction Stop
        }
        catch {
            Write-Host "[ERROR] PostgreSQL is not running and could not be started automatically: $($_.Exception.Message)" -ForegroundColor Red
            exit 1
        }
    }
    $pgReady = Wait-UntilReady -Label "PostgreSQL (127.0.0.1:5432)" -Check { Test-Port 5432 } -TimeoutSeconds 20
} else {
    Write-Host "[READY] PostgreSQL (127.0.0.1:5432)" -ForegroundColor Green
}
if (-not $pgReady) { exit 1 }

# 2. Redis-compatible broker (Memurai service; avoid broken 2016 redis-server.exe)
if (-not (Test-RedisPing)) {
    & (Join-Path $root "start-redis.ps1")
    if ($LASTEXITCODE -ne 0) { exit 1 }
} else {
    Write-Host "[READY] Redis broker (PONG on 127.0.0.1:6379)" -ForegroundColor Green
}

# 3. Ollama
if (-not (Test-Port 11434)) {
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "[ERROR] Ollama CLI not found on PATH." -ForegroundColor Red
        exit 1
    }
    Write-Host "Starting Ollama..." -ForegroundColor Yellow
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "ollama serve"
    )
    $ollamaReady = Wait-UntilReady -Label "Ollama (127.0.0.1:11434)" -Check {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -Method Get -TimeoutSec 3
        return [bool]$r
    } -TimeoutSeconds 30
    if (-not $ollamaReady) { exit 1 }
} else {
    Write-Host "[READY] Ollama (127.0.0.1:11434)" -ForegroundColor Green
}

# 4. FastAPI (detect non-project port conflicts)
$fastapiProcessPattern = "uvicorn.*app\.main:app"
$fastapiMatches = Get-ProjectProcessMatches -Pattern $fastapiProcessPattern
if (Test-Port 8000) {
    $owners = Get-PortOwners 8000
    $isOwnApi = @($owners | Where-Object { $_.CommandLine -match "uvicorn.*app\.main:app" -or $_.ProcessId -in $fastapiMatches.ProcessId }).Count -gt 0 -or $fastapiMatches.Count -gt 0
    if (-not $isOwnApi) {
        $ownerInfo = ($owners | ForEach-Object { "$($_.Name) (PID $($_.ProcessId))" }) -join ", "
        Write-Host "[ERROR] Port 8000 conflict: already in use by $ownerInfo" -ForegroundColor Red
        exit 1
    }
    Write-Host "[READY] FastAPI already running on 127.0.0.1:8000" -ForegroundColor Green
} else {
    # An existing process can be warming up. Never terminate it automatically.
    if ($fastapiMatches.Count -gt 0) {
        throw "An existing project process has not opened its port yet. Check its status before restarting."
    }
    Write-Host "Starting FastAPI..." -ForegroundColor Yellow
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
        "`$env:APP_ENV='$appEnv'; & '$activate'; Set-Location '$backend'; uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
    )
    $apiReady = Wait-UntilReady -Label "FastAPI readiness (/api/v1/health/ready)" -Check {
        $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health/ready" -UseBasicParsing -TimeoutSec 3
        return $r.StatusCode -eq 200
    } -TimeoutSeconds 60
    if (-not $apiReady) { exit 1 }
}

# 5. Separate solo Celery workers (prevent duplicate queue workers)
foreach ($queueName in @("media-intelligence", "media-intelligence-backfill", "media-intelligence-recovery")) {
    $pattern = "celery.*app\.core\.celery_app.*\bworker\b.*-Q\s+$queueName(?:\s|,|$)"
    if ((Get-ProjectProcessMatches -Pattern $pattern).Count -eq 0) {
        Write-Host "Starting Celery worker for $queueName..." -ForegroundColor Yellow
        Start-Process powershell -WindowStyle Hidden -ArgumentList @(
            "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
            "`$env:APP_ENV='$appEnv'; & '$activate'; Set-Location '$backend'; celery -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo -n $queueName@%h -Q $queueName"
        )
    } else {
        Write-Host "[READY] Celery worker ($queueName) already running" -ForegroundColor Green
    }
}

# 6. Single Celery Beat scheduler (guard strictly against duplicates)
$celeryBeatPattern = "celery.*app\.core\.celery_app.*\bbeat\b"
$beatTree = @(Get-ProjectProcessMatches -Pattern $celeryBeatPattern)
$celeryBeat = @($beatTree | Where-Object { $_.ParentProcessId -notin $beatTree.ProcessId })
if ($celeryBeat.Count -eq 0) {
    Write-Host "Starting Celery Beat..." -ForegroundColor Yellow
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
        "`$env:APP_ENV='$appEnv'; & '$activate'; Set-Location '$backend'; celery -A app.core.celery_app:celery_app beat --loglevel=info"
    )
} elseif ($celeryBeat.Count -gt 1) {
    throw "Multiple independent Beat schedulers detected. Check the process owners before restarting."
} else {
    Write-Host "[READY] Celery Beat already running" -ForegroundColor Green
}

# 7. Next.js Frontend (detect port 3000 conflicts and pass APP_ENV)
$frontendProcessPattern = "next.*(VEE_Technologies|\bfrontend\b)|npm.*run.*(dev|start)"
$frontendMatches = Get-ProjectProcessMatches -Pattern $frontendProcessPattern
if (Test-Port 3000) {
    $owners = Get-PortOwners 3000
    $isOwnWeb = @($owners | Where-Object { $_.CommandLine -match "next|VEE_Technologies" }).Count -gt 0 -or $frontendMatches.Count -gt 0
    if (-not $isOwnWeb) {
        $ownerInfo = ($owners | ForEach-Object { "$($_.Name) (PID $($_.ProcessId))" }) -join ", "
        Write-Host "[ERROR] Port 3000 conflict: already in use by $ownerInfo" -ForegroundColor Red
        exit 1
    }
    Write-Host "[READY] Dashboard already running on http://127.0.0.1:3000" -ForegroundColor Green
} else {
    # An existing process can be warming up. Never terminate it automatically.
    if ($frontendMatches.Count -gt 0) {
        throw "An existing project process has not opened its port yet. Check its status before restarting."
    }
    $nextCmd = if ($ProductionFrontend) {
        "`$env:APP_ENV='$appEnv'; Set-Location '$frontend'; npm run start -- --hostname 127.0.0.1 --port 3000"
    } else {
        "`$env:APP_ENV='$appEnv'; Set-Location '$frontend'; npm run dev -- --hostname 127.0.0.1"
    }
    Write-Host "Starting dashboard..." -ForegroundColor Yellow
    Start-Process powershell -WindowStyle Hidden -ArgumentList @(
        "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", $nextCmd
    )
}

Write-Host ""
Write-Host "Waiting for full application readiness..." -ForegroundColor Cyan

$apiReady = Wait-UntilReady -Label "FastAPI (/api/v1/health/ready)" -Check {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:8000/api/v1/health/ready" -UseBasicParsing -TimeoutSec 3
    return $r.StatusCode -eq 200
} -TimeoutSeconds 60

$dashboardReady = Wait-UntilReady -Label "Dashboard (http://127.0.0.1:3000)" -Check {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:3000" -UseBasicParsing -TimeoutSec 5
    return $r.StatusCode -eq 200
} -TimeoutSeconds 90

Write-Host ""
Write-Host "Running readiness check..." -ForegroundColor Cyan
& "$root\check-media-intelligence.ps1"

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    # FastAPI lifespan and the scheduled catch-up check already enqueue recovery.
    if (-not $NoBrowser) {
        Write-Host ""
        Write-Host "Opening dashboard..." -ForegroundColor Green
        Start-Process "http://localhost:3000"
    }
    exit 0
} else {
    Write-Host ""
    Write-Host "Dashboard not opened because the system is not fully ready." -ForegroundColor Red
    exit 1
}
