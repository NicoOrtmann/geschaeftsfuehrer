# Auto-Shorts · offene Prüfgrenze am 29.12.2026

**Wie soll die Kompositionsprüfung künftig innerhalb der vorgeschriebenen Prozesssperre ausgeführt werden?**

Der vorhandene Test `test_je_kanal_drei_looks_fuenf_cover_eigene_kompositionen` in `tests/test_s3_looks.py` startet `npx.cmd`. Die zulässige Offline-Umgebung blockierte das am Altstand und bei wiederholten Regressionen mit `PermissionError: offline: npx.cmd`. Der Gesamtlauf liefert deshalb Exit 1. Keine Lockerung und kein Umgehen der Sperre, kein Ändern bestehender Tests. Die nachfolgende Gruppe `s3_render_props` besteht im gemeinsamen Lauf.

Die separate Lautheitsprobe `test_normalisieren_auf_minus_14` ist mangels Referenzvideo übersprungen. Für eine spätere Abnahme werden ein freigegebener lokaler Kompositionsprüfweg und eine passende lokale Referenz benötigt. Keine anderen Pakete warten darauf.

[Abschlussbericht](docs/QUALITAET-2812.md)
