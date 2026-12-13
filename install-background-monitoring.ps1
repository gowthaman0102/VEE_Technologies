$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backend = Join-Path $root "backend"
$redisDirectory = Join-Path $root "redis"
$redisExecutable = Join-Path $redisDirectory "redis-server.exe"
$celeryExecutable = Join-Path $root ".venv\Scripts\celery.exe"

foreach ($path in @($redisExecutable, $celeryExecutable)) {
    if (-not (Test-Path $path)) {
        throw "Required executable not found: $path"
    }
}

$userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
$principal = New-ScheduledTaskPrincipal `
    -UserId $userId `
    -LogonType Interactive
$settings = New-ScheduledTaskSettingsSet `
    -RestartCount 999 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries

$redisAction = New-ScheduledTaskAction `
    -Execute $redisExecutable `
    -Argument "--bind 127.0.0.1 --port 6379" `
    -WorkingDirectory $redisDirectory

$waitForRedis = @"
`$attempt = 0
while (`$attempt -lt 60 -and -not (Test-NetConnection -ComputerName 127.0.0.1 -Port 6379 -InformationLevel Quiet -WarningAction SilentlyContinue)) {
    Start-Sleep -Seconds 2
    `$attempt++
}
if (`$attempt -ge 60) { throw 'Redis did not start on 127.0.0.1:6379' }
Set-Location '$backend'
"@

$workerCommand = "$waitForRedis; & '$celeryExecutable' -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo -n live@%h -Q media-intelligence"
$archiveCommand = "$waitForRedis; & '$celeryExecutable' -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo -n archive@%h -Q media-intelligence-backfill"
$recoveryCommand = "$waitForRedis; & '$celeryExecutable' -A app.core.celery_app:celery_app worker --loglevel=info --pool=solo -n recovery@%h -Q media-intelligence-recovery"
$beatCommand = "$waitForRedis; & '$celeryExecutable' -A app.core.celery_app:celery_app beat --loglevel=info"
$workerAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$workerCommand`""
$archiveAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$archiveCommand`""
$recoveryAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$recoveryCommand`""
$beatAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$beatCommand`""

Register-ScheduledTask `
    -TaskName "NovaCops_Redis" `
    -Action $redisAction `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Nova Cops Redis broker" `
    -Force | Out-Null

Register-ScheduledTask `
    -TaskName "NovaCops_CeleryWorker" `
    -Action $workerAction `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Nova Cops Celery Worker" `
    -Force | Out-Null

Register-ScheduledTask `
    -TaskName "NovaCops_ArchiveWorker" `
    -Action $archiveAction `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Nova Cops Archive Worker" `
    -Force | Out-Null

Register-ScheduledTask `
    -TaskName "NovaCops_RecoveryWorker" `
    -Action $recoveryAction `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Nova Cops Recovery Worker" `
    -Force | Out-Null

Register-ScheduledTask `
    -TaskName "NovaCops_CeleryBeat" `
    -Action $beatAction `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Nova Cops Celery Beat" `
    -Force | Out-Null

Write-Host "Installed Redis, Celery Worker, and Celery Beat startup tasks for $userId." -ForegroundColor Green
Write-Host "They will start at the next sign-in. Current app services remain running." -ForegroundColor Green
