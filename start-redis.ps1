# Start compatible local Redis broker (Memurai Windows service or Docker/WSL fallback)
$ErrorActionPreference = "Stop"

function Test-RedisPing {
    $memuraiCli = "C:\Program Files\Memurai\memurai-cli.exe"
    if (Test-Path $memuraiCli) {
        $pong = (& $memuraiCli -h 127.0.0.1 -p 6379 ping 2>$null)
        if ($pong -eq "PONG") { return $true }
    }

    $venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        $pyOut = (& $venvPython -c "import redis; c=redis.Redis(host='127.0.0.1', port=6379, socket_connect_timeout=2, socket_timeout=2); print('PONG' if c.ping() else '')" 2>$null)
        if ($pyOut -eq "PONG") { return $true }
    }

    return $false
}

if (Test-RedisPing) {
    Write-Host "[READY] Redis-compatible broker is responding (PONG) on 127.0.0.1:6379" -ForegroundColor Green
    exit 0
}

$memuraiService = Get-Service -Name "Memurai" -ErrorAction SilentlyContinue
if ($memuraiService) {
    Write-Host "Starting Memurai Redis-compatible service..." -ForegroundColor Yellow
    try {
        if ($memuraiService.Status -ne "Running") {
            Start-Service -Name "Memurai" -ErrorAction Stop
        }
    }
    catch {
        Write-Host "[ERROR] Failed to start Memurai Windows service: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "Run as Administrator: Start-Service Memurai" -ForegroundColor Yellow
        exit 1
    }

    $deadline = (Get-Date).AddSeconds(20)
    while ((Get-Date) -lt $deadline) {
        if (Test-RedisPing) {
            Write-Host "[READY] Memurai Redis-compatible service is running (PONG) on 127.0.0.1:6379" -ForegroundColor Green
            exit 0
        }
        Start-Sleep -Milliseconds 500
    }

    Write-Host "[ERROR] Memurai started but did not answer PING on 127.0.0.1:6379 within 20s." -ForegroundColor Red
    exit 1
}

Write-Host "[ERROR] No compatible Redis service (Memurai) found on Windows." -ForegroundColor Red
Write-Host "The legacy 2016 redis\redis-server.exe binary triggers Illegal System DLL Relocation on Windows 11." -ForegroundColor Yellow
Write-Host "Install/start Memurai for Windows, or run Redis via WSL2/Docker bound to 127.0.0.1:6379." -ForegroundColor Yellow
exit 1
