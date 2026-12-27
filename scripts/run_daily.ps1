# Esegue l'agente GiornaleTech con il venv del progetto.
# Usato dal Task Scheduler di Windows alle 8:00.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Error "Virtual environment non trovato: crea .venv e installa i requirements (vedi README.md)"
}
& $python -m giornaletech.main
exit $LASTEXITCODE
