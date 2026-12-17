$ErrorActionPreference = "SilentlyContinue"

Write-Host "Stopping AI Media Intelligence..." -ForegroundColor Yellow

# Pause NovaCops Windows Scheduled Tasks temporarily if running, so Task Scheduler does not immediately respawn stopped workers.
foreach ($taskName in @("NovaCops_CeleryWorker", "NovaCops_ArchiveWorker", "NovaCops_RecoveryWorker", "NovaCops_CeleryBeat")) {
    $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($task -and $task.State -eq "Running") {
        Write-Host "Stopping scheduled task $taskName..." -ForegroundColor Yellow
        Stop-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    }
}

$pattern = "(uvicorn.*app\.main:app)|(celery.*app\.core\.celery_app)|(next.*(VEE_Technologies|\bfrontend\b))|(npm.*run.*(dev|start))"

$processes = Get-CimInstance Win32_Process |
    Where-Object {
        $_.Name -in @("python.exe", "pythonw.exe", "uvicorn.exe", "celery.exe", "node.exe") -and
        $_.CommandLine -match [regex]::Escape($PSScriptRoot) -and $_.CommandLine -match $pattern
    }

if (-not $processes) {
    Write-Host "No project application processes found."
}
else {
    foreach ($process in $processes) {
        Write-Host ("Stopping PID {0} ({1})" -f $process.ProcessId, $process.Name)
        taskkill.exe /PID $process.ProcessId /T /F | Out-Null
    }
}

Start-Sleep -Seconds 2

$remaining = Get-CimInstance Win32_Process |
    Where-Object {
        $_.Name -in @("python.exe", "pythonw.exe", "uvicorn.exe", "celery.exe", "node.exe") -and
        $_.CommandLine -match [regex]::Escape($PSScriptRoot) -and $_.CommandLine -match $pattern
    }

Write-Host ""

if ($remaining) {
    Write-Host "Some application processes are still running:" -ForegroundColor Red
    $remaining | Select-Object ProcessId, Name, CommandLine | Format-Table -AutoSize
    exit 1
}
else {
    Write-Host "AI Media Intelligence stopped cleanly (PostgreSQL and Memurai data preserved)." -ForegroundColor Green
    exit 0
}
