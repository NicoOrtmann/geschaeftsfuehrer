# Auto-Shorts · lokale Qualität 28.12.2026
Weiter · Bericht lesen, über Merge entscheiden, danach je Kanal ein Entwurf mit GF_POSTEN=0.
Ziel · Alle acht Pakete der [Spec](docs/specs/CODEX-QUALITAET-2812.md) ausschließlich in dieser Arbeitskopie prüfen.

Branch `codex/gf-qualitaet-2812` ab 403b37c. Begonnen von Codex, ab 20:08 fortgeführt von Claude Code. Kein Push, kein Merge, keine externe Aktion, Betrieb unverändert. [Bericht](docs/QUALITAET-2812.md) mit Zahlen, Tabellen und Befehlen.

## Stand der Pakete
| Paket | Status | Commits |
|---|---|---|
| 1 Diagnose | fertig | c49c8e6, 6891290, c2e991b |
| 2 Noten | fertig | 6360abb, 2cf982f |
| 3 Endfassung | fertig | 5824337, 082b6a9 |
| 4 Echoes | fertig, Wirkung auf echte Noten offen | 082b6a9, 2cf982f |
| 5 Try AI | fertig, realer fehlender Sieger vom 28.12. 12:40 UTC nicht mehr feststellbar | 9fb17ec, adbb9d9, 9674fb7 |
| 6 Ausfälle, Zeit, Termin | fertig | 0900976, a5b562c, 2cf982f |
| 7 Durchgang, Bild, Untertitel | fertig, Tonversatz an echten Videos nicht prüfbar | 3371fe6, 9674fb7 |
| 8 Abschluss | Bericht, Lessons, unabhängiges Review | siehe git log |

a5b562c nie ohne 2cf982f übernehmen: Sonst gilt die reguläre Antwort `publishing` als unklarer Versand.

## Offen
- Nico: Merge, Entwurf mit echtem Kontingent, bei Bedarf Vorrang zwischen Rotation und gelernten Regeln.
- `main` hat neuere Zustands-Commits (mindestens be0189b). Vor dem Merge abgleichen, `gf/posted.json`, `gf/themen.json` und Logs von `main` behalten.
- Ein Probe-Merge gegen den lokalen `main` (be0189b) lief ohne Konflikte.
- Die Projektkarte im Vault ist nicht geändert. Die Spec erlaubt nur diesen Ordner, der Vault-Sync würde pushen.
- Nächster Befehl `py -3.12 -B gf/diagnose_2812.py`.

## 6a · Modelle
0900976. Zeitattrappe, Parser, Ausweichrouten und Grenzen. 7 von 9 ersten Testmethoden rot, nach Korrektur 12 neue und 30 weitere grün. 420 s je auto.llm, laufende Socket-Lesevorgänge können überziehen. Nächster Befehl `py -3.12 -B tools/gf_offline.py q28_text q28_noten stimme stimmen_b demopruefung`.
