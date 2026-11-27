$ErrorActionPreference = "Stop"
$Script = (Resolve-Path ".\collect.ps1").Path
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`""
$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "ZombieCash-Telegram-Analytics" -Action $Action -Trigger $Trigger -Description "Read-only hourly Telegram analytics collection" -Force
Write-Host "Hourly collection scheduled." -ForegroundColor Green
