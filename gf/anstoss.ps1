# Notfall-Anstoss: startet den Cloud-Lauf per workflow_dispatch, falls GitHubs Zeitplan nicht gefeuert hat.
# Aufruf (Windows-Aufgabe ~12 Min nach dem Cron): powershell -File anstoss.ps1 -Aufgabe produziere -Nischen geschichte
param([string]$Aufgabe = "produziere", [string]$Nischen = "geschichte", [string]$Posten = "1")
Set-Location $PSScriptRoot\..
$log = "$PSScriptRoot\log\anstoss.log"
$runs = gh run list -L 5 --json createdAt,event,status | ConvertFrom-Json
$frisch = $runs | Where-Object { ((Get-Date).ToUniversalTime() - ([datetime]$_.createdAt).ToUniversalTime()).TotalMinutes -lt 25 }
if ($frisch) { Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: Lauf vorhanden ($($frisch[0].event)) -> nichts zu tun"; exit 0 }
gh workflow run "Geschaeftsfuehrer (FreeLLM)" -f aufgabe=$Aufgabe -f nischen="$Nischen" -f posten=$Posten
Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: Zeitplan hat nicht gefeuert -> per Hand gestartet"
