# Auto-Shorts · lokale Qualität 28.12.2026
Weiter · Endfassung beider Kanäle an Stimmenentscheidung binden.
Ziel · Alle acht Pakete der [Spec](docs/specs/CODEX-QUALITAET-2812.md) ausschließlich in dieser Arbeitskopie prüfen.

Branch `codex/gf-qualitaet-2812` ab 403b37c plus Auftrag 98853ca. Keine Betriebsänderung oder externe Aktion. Laufende Arbeiten in getrennten Dateien, kein Merge.

## 1 · Diagnose
c49c8e6 und 6891290. 55 beobachtete IDs inkl. Reserve, 87 Versuche, 18 Termine mit Ordner, 0 öffentliche Belege. 8 Diagnosetests grün. Unvollständiger 28.12. bis 17:08 UTC.
Erster Standardlauf scheiterte am isolierten tzdata-Import in drei Gruppen. Nach Korrektur 28/30 Bestandsgruppen grün inkl. 119 S1 und 20 Bildjahr. Nach Ergänzung der für S3 fehlenden lokalen Testdateien beide Props-Tests grün, S3-Looks 20 bestanden, 1 ohne Referenzvideo übersprungen, 1 durch npx-Prozesssperre blockiert. Sperre bleibt bestehen. Nächster Befehl `py -3.12 -B tools/gf_offline.py q28_noten betrieb_2612`.

## 2 · Noten
6360abb. Altstand 37 rote Unterfälle. 5 neue und 4 bestehende Tests grün. Kurz- und Langform erhalten je Rolle dasselbe Variantenfeld und Belegmaterial. Bei gleicher Summe bleibt die erste Variante vorn. Ein vorhandenes vollständiges unabhängiges Urteil zählt wie bisher. Keine neue Mindestzahl. Nächster Befehl `py -3.12 -B tools/gf_offline.py q28_trick demopruefung`.

## 5 · Experimente, parallel vorgezogen
9fb17ec. 7 von 8 ersten Testmethoden rot, nach Korrektur 9 neue und 37 Bestandsprüfungen grün. Zwei Desktop-Pfade vor der letzten Leerfeldkorrektur grün. Synthetischer Lernplan erreicht Autor. String "false", Gleichstand, gleiche Ausgabe und fehlender Nachweis sperren. Der reale fehlende Sieger bleibt ungeklärt. Weiter mit `py -3.12 -B tools/gf_offline.py q28_text`.
