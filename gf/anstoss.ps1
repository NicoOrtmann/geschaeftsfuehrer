# Notfall-Anstoss (Windows-Aufgaben "GF Anstoss HHMM", ~12 Min nach jedem Slot).
# 1) Laeuft die Takt-Kette (GitHub, ohne PC)? Wenn nicht -> neu starten.
# 2) Gab es fuer diesen Slot keinen Geschaeftsfuehrer-Lauf? -> per Hand starten.
# S1: Lock-Datei -> hoechstens 1 Anstoss gleichzeitig (mehrere Aufgaben nach dem Aufwachen des PCs starten sonst parallel).
param([string]$Aufgabe = "produziere", [string]$Nischen = "geschichte", [string]$Posten = "1")
Set-Location $PSScriptRoot\..
$log = "$PSScriptRoot\log\anstoss.log"
$lock = "$PSScriptRoot\log\anstoss.lock"
$jetzt = (Get-Date).ToUniversalTime()

if ((Test-Path $lock) -and ((Get-Date) - (Get-Item $lock).LastWriteTime).TotalMinutes -ge 30) {
    Remove-Item $lock -ErrorAction SilentlyContinue   # verwaister Lock (Absturz) -> freigeben
}
try {
    # CreateNew ist atomar: von zwei gleichzeitigen Starts bekommt nur einer die Datei
    $fs = [System.IO.File]::Open($lock, [System.IO.FileMode]::CreateNew)
    $fs.Close()
} catch {
    Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: anderer Anstoss laeuft (Lock) -> nichts zu tun"
    exit 0
}
try {
    $takt = gh run list -w "takt.yml" -L 3 --json status | ConvertFrom-Json
    if (-not ($takt | Where-Object { $_.status -in @('in_progress', 'queued', 'waiting', 'pending', 'requested') })) {
        gh workflow run "takt.yml"
        Add-Content $log "$(Get-Date -Format s) Takt-Kette stand -> neu gestartet"
    }

    $runs = gh run list -w "geschaeftsfuehrer.yml" -L 5 --json createdAt,event,status | ConvertFrom-Json
    $frisch = $runs | Where-Object { ($jetzt - ([datetime]$_.createdAt).ToUniversalTime()).TotalMinutes -lt 25 }
    if ($frisch) {
        Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: Lauf vorhanden ($($frisch[0].event)) -> nichts zu tun"
    } else {
        gh workflow run "geschaeftsfuehrer.yml" -f aufgabe=$Aufgabe -f nischen="$Nischen" -f posten=$Posten
        Add-Content $log "$(Get-Date -Format s) ${Aufgabe} ${Nischen}: kein Lauf fuer diesen Slot -> per Hand gestartet"
    }
} finally {
    Remove-Item $lock -ErrorAction SilentlyContinue
}
