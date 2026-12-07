# Startet eine Aufgabe des FreeLLM-Geschaeftsfuehrers (aufgerufen von den Windows-Aufgaben "GF ...").
# Beispiel: lauf.ps1 produziere geschichte   |   lauf.ps1 plan   |   lauf.ps1 bericht
param([Parameter(ValueFromRemainingArguments = $true)] [string[]] $Aufgabe)
$ErrorActionPreference = "Continue"
$root = "C:\Code\geschaeftsfuehrer"
$logDir = Join-Path $root "gf\log"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir ("task_" + (Get-Date -Format "yyyy-MM-dd") + ".log")
function Schreib($t) { Add-Content -Path $log -Value ("[" + (Get-Date -Format "HH:mm:ss") + "] " + $t) -Encoding UTF8 }

# Posten an/aus: Datei POSTEN_AUS im Projektordner stoppt alle Posts sofort
$env:GF_POSTEN = if (Test-Path (Join-Path $root "POSTEN_AUS")) { "0" } else { "1" }
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONIOENCODING = "utf-8"

# FreeLLMAPI-Desktop muss laufen (Port 31415)
if (-not (Get-NetTCPConnection -LocalPort 31415 -State Listen -ErrorAction SilentlyContinue)) {
    Schreib "FreeLLMAPI laeuft nicht -> starte App"
    Start-Process "$env:LOCALAPPDATA\Programs\freellmapi-desktop\FreeLLMAPI.exe"
    for ($i = 0; $i -lt 24 -and -not (Get-NetTCPConnection -LocalPort 31415 -State Listen -ErrorAction SilentlyContinue); $i++) { Start-Sleep 5 }
}
if (-not (Get-NetTCPConnection -LocalPort 31415 -State Listen -ErrorAction SilentlyContinue)) {
    Schreib "ABBRUCH: FreeLLMAPI nicht erreichbar"; exit 1
}

# nie zwei Produktionen gleichzeitig
$sperre = Join-Path $root "gf\.laeuft"
if ((Test-Path $sperre) -and ((Get-Date) - (Get-Item $sperre).LastWriteTime).TotalMinutes -lt 90) {
    Schreib "uebersprungen: andere Aufgabe laeuft noch ($($Aufgabe -join ' '))"; exit 0
}
Set-Content $sperre (Get-Date).ToString("s")
try {
    Schreib ("START " + ($Aufgabe -join " ") + " (GF_POSTEN=" + $env:GF_POSTEN + ")")
    Set-Location $root
    & py -3.12 -u gf\gf.py @Aufgabe 2>&1 | ForEach-Object { "$_" } | Out-File -FilePath $log -Append -Encoding utf8
    Schreib ("ENDE rc=" + $LASTEXITCODE)
} finally {
    Remove-Item $sperre -ErrorAction SilentlyContinue
}
