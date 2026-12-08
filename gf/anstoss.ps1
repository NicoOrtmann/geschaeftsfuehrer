# Notfall-Anstoss (Windows-Aufgaben "GF Anstoss HHMM", ~12 Min nach jedem Slot).
# 1) Laeuft die Takt-Kette (GitHub, ohne PC)? Wenn nicht -> neu starten.
# 2) Gab es fuer diesen Slot keinen Geschaeftsfuehrer-Lauf? -> per Hand starten.
param([string]$Aufgabe = "produziere", [string]$Nischen = "geschichte", [string]$Posten = "1")
Set-Location $PSScriptRoot\..
$log = "$PSScriptRoot\log\anstoss.log"
$jetzt = (Get-Date).ToUniversalTime()

$takt = gh run list -w "takt.yml" -L 3 --json status | ConvertFrom-Json
if (-not ($takt | Where-Object { $_.status -in @('in_progress', 'queued', 'waiting', 'pending', 'requested') })) {
    gh workflow run "takt.yml"
    Add-Content $log "$(Get-Date -Format s) Takt-Kette stand -> neu gestartet"
}

$runs = gh run list -w "geschaeftsfuehrer.yml" -L 5 --json createdAt,event,status | ConvertFrom-Json
$frisch = $runs | Where-Object { ($jetzt - ([datetime]$_.createdAt).ToUniversalTime()).TotalMinutes -lt 25 }
if ($frisch) { Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: Lauf vorhanden ($($frisch[0].event)) -> nichts zu tun"; exit 0 }
gh workflow run "geschaeftsfuehrer.yml" -f aufgabe=$Aufgabe -f nischen="$Nischen" -f posten=$Posten
Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: kein Lauf fuer diesen Slot -> per Hand gestartet"
