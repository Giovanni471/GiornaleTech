# Registra l'attivita" pianificata di Windows: GiornaleTech ogni giorno alle 8:00.
# Esegui una volta dal PowerShell del tuo utente (non richiede amministrazione).
param(
    [string]$TaskName = "GiornaleTech Daily",
    [string]$At = "08:00"
)

$runDaily = Join-Path $PSScriptRoot "run_daily.ps1"
if (-not (Test-Path $runDaily)) {
    Write-Error "scripts\run_daily.ps1 non trovato"
}

$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$runDaily`""
$trigger = New-ScheduledTaskTrigger -Daily -At $At
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Force -Description "Digest quotidiano di news tech via email (GiornaleTech)"

Write-Host "Attivita' pianificata '$TaskName' registrata per alle $At."
Write-Host "Nota: l'attivita' gira quando l'utente e' loggato. Per modificarla: schtasks /Query /TN '$TaskName' /V /FO LIST"
