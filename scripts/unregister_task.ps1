# Rimuove l'attivita' pianificata GiornaleTech.
param(
    [string]$TaskName = "GiornaleTech Daily"
)

Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
Write-Host "Attivita' pianificata '$TaskName' rimossa."
