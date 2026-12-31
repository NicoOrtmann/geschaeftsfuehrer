# Auto-Shorts · Übergabe vom 31.12.2026 (feste Sprechtexte)
Weiter · Offene Entscheidungen klären (Längengrenze 34 s, Hook-Rotation), dann Cloud-Probelauf mit posten=0. Nicht gepusht.
Ziel · Try AI aus 24 Karten mit fest freigegebenem Sprechtext und Caption. Kein Modell schreibt oder prüft Text.
Stand · Auswahl `gf/themenkarten.py`, Bau `gf/tryai_karten.py`, Ton `gf/ton.py`. Freigabe-Hash nur über `tools/karte_freigeben.py`.
Test · `py -3.12 -B tools/gf_offline.py betrieb themenkarten`; Muster `py -3.12 -B tools/karten_probe.py <ziel> [karte-id ...]`.
Offen · ram-preis-ki und ki-lieblingszahl liegen geschätzt über 34 s und werden nicht gebaut. Die Hook-Rotation (21 von 24 Einstiegen "ergebnis") lässt rechnerisch nur rund 8 statt 28 Videos in 14 Tagen zu. ki-hochzeit und wasser-pro-ki-frage haben weniger als 3 Bildmotive.

---


# Auto-Shorts · Übergabe vom 29.12.2026
Weiter · [Abschlussbericht](QUALITAET-2812.md) lesen und die unten getrennten lokalen Stände abgleichen. Keine automatische Übernahme.
Ziel · Alle acht Pakete der [Spec](specs/CODEX-QUALITAET-2812.md) isoliert untersuchen, reparieren und prüfen.

**Arbeitskopie** `C:/Code/GF-Qualitaet-2812` auf `codex/gf-qualitaet-2812`. Basis und Loggrenze `403b37c`, 28.12.2026, 17:08 UTC. Geprüfter Code `2cde965`, Bericht und Lessons `e5a4b26`. Die späteren Änderungen betreffen nur die Übergabe.

**Entscheidung** Die lokalen Regressionen belegen die Korrekturen. Der Gesamtbefehl endet mit Exit 1. Keine Live-Abnahme. Kein echter Dienst, keine Veröffentlichung, kein Nachholen und keine Änderung an Betrieb, Zeitplan, Zugangsdaten, Konten, Vault oder Hauptkopie durch diesen Auftrag.

## Abgeglichene Stände

Codex begann die Prüfung, Claude Code setzte während der Unterbrechung auf demselben Zweig fort und sicherte unter anderem die offenen Änderungen `5824337` und `a5b562c`. `07c1d92` enthält nur eine Übergabenotiz. `efcf080` verlagerte die versionierte Übergabe unter `docs`. Der vorhandene lokale Merge `7ee1bec` hat `9933f3d` und `efcf080` als Eltern. Er wurde nicht von diesem Codex-Lauf erstellt. Externer Stand unbekannt. Die Korrekturen `411fade` bis `2cde965` und der aktualisierte Bericht entstanden nach diesem Merge. Die ursprüngliche Merge-Empfehlung ist damit überholt.

Die maßgebliche Übergabe ist diese versionierte Datei. `_HANDOVER.md` liegt als lokaler Verweis nur in der Prüfkopie, damit die eigenständige Übergabe der Hauptkopie erhalten bleibt. Vor Wiederaufnahme Branch, Status und laufende Prüfungen prüfen. Keine gemeinsame temporäre Prüfkopie aufräumen.

## Paketstände

Die Zahlen vor der Reparatur beziehen sich auf die damaligen Regressionen. Rote Teilfälle und bestandene Testmethoden sind unterschiedliche Zähleinheiten. Für die genannten Gruppen gilt jeweils `py -3.12 -B tools/gf_offline.py` gefolgt von den Gruppennamen.

| Paket | Stand und Beleg | Offen oder nächste lokale Gegenprobe |
|---|---|---|
| 1 · Diagnose | `c49c8e6` `6891290` `c2e991b` `2cde965`. Anfangs fehlten installierte Pakete und S3-Dateien in der Isolation. `q28_diagnose` 8 grün. 56 Soll, 55 beobachtet, 87 Versuche, 18 Ordner, 0 öffentliche Belege. | Tagesende nach 17:08 UTC fehlt. Diagnosebefehl unten. |
| 2 · Noten | `6360abb` `2cf982f` `ecccd27`. 37 rote Teilfälle vor Korrektur. `q28_noten` 7 grün einschließlich Kurzantworten und Grenzwerten. | Echte Niedrignoten bleiben möglich. `q28_noten stimme` |
| 3 · Endfassung | `5824337` `082b6a9` `411fade` `99a8b31`. Bei `q28_text` vorher zwölf Fehlschläge und zwei Fehler. Jetzt `q28_text` 7 und `q28_bindung` 5 grün. | Dienste und Hörprobe offen. `q28_text q28_bindung stimmen_b` |
| 4 · Echoes | `082b6a9` `411fade` `99a8b31`. Zwölf rote Beleg-Teilfälle am Altstand. `q28_echoes` 21 und `q28_beleggrenzen` 6 grün. | Wirkung der Rotation auf echte Noten offen. `q28_echoes q28_beleggrenzen wochenbrief` |
| 5 · Try AI | `9fb17ec` `adbb9d9` `9674fb7` `6bb6190` `55156a2`. Fünf rote Verneinungsfälle vor letzter Korrektur. `q28_trick` 9, `q28_tryai_kritik` 2 und `q28_bildtext` 10 grün. | Fehlender Sieger vom 28.12. um 12:40 nicht eindeutig rekonstruierbar. `q28_trick q28_tryai_kritik q28_bildtext` |
| 6 · Zeit und Wiederanlauf | `0900976` `a5b562c` `2cf982f` `99a8b31`. Sieben von neun frühen Budgetmethoden rot. `q28_budget` 12, `q28_termine` 12 und `q28_review` 6 grün. | Kein verteilter Sperrnachweis. Socket-Lesen kann überziehen. `q28_budget q28_termine q28_review` |
| 7 · Durchgang und Medien | `3371fe6` `9674fb7` `411fade` `2cde965`. Vorher 9 von 12 Durchgangsmethoden rot, darunter fünf Fehlfreigaben. `q28_durchgang` 12, `q28_bild_thema` 6 und `q28_archiv` 2 grün. Untertitelprobe bestanden. | Keine echte Tonsynchronität geprüft. `q28_durchgang q28_bild_thema q28_archiv` |
| 8 · Abnahme | `e5a4b26`. Unabhängige Diff-Prüfung mit Nachprüfung. 44 von 45 Gruppen grün. 300 von 302 Unittests bestanden, darunter alle 125 neuen. Zusätzlich 119 und 20 Einzelprüfungen bestanden. | [Offene S3-Prüfung](../QUESTIONS.md). Ein Fehler durch gesperrtes `npx.cmd` und eine übersprungene Lautheitsprobe ohne Referenz. |

`a5b562c` braucht zwingend die Folgekorrektur `2cf982f` für `publishing`. Unklare Ausgänge bleiben gesperrt. Keine Wiederholung ohne Abgleich.

## Lokale Reproduktion

```powershell
git status --short --branch
git log -8 --oneline
py -3.12 -B gf/diagnose_2812.py --bis 2026-12-28
$gruppen = (Get-ChildItem tests/test_*.py).BaseName -replace '^test_', ''
py -3.12 -B tools/gf_offline.py @gruppen
node tools/untertitel_probe.mjs
git diff --check 403b37c..HEAD
```

Gesamtlauf `_tmp/codex-gesamt.log`, Vergleich `_tmp/codex-basis-9vimmqk4/vergleich.log`, beide lokal und nicht versioniert. Die Prüfkopie des Gesamtlaufs stimmte byteweise mit 31 Python-Modulen, 45 Testdateien und acht Studio-Dateien überein. Alle bestehenden Tests und Produktionsdateien blieben unverändert.

Nächste fachliche Abnahme erst nach separater Freigabe mit je einem Entwurf ohne Veröffentlichung. Eingangs- und Endfassung, konkrete Belege, Modellwechsel, Aufrufzahlen, Bild 0, gesprochene Wörter und Untertitel zusammen prüfen. Bei weiterhin widersprüchlicher Rotation soll Nico die Priorität der Anforderungen festlegen. Eine spätere Veröffentlichung ist eine eigene Entscheidung.
