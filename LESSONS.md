# LESSONS – geschaeftsfuehrer (TikTok-Automatik)

Format: **Fehler → Ursache → neue Regel → wo umgesetzt**. Neueste oben. Vor Code-Änderungen die neuesten 15 Einträge lesen.

## 12.12.2026 – Session S1 (Abschluss, Claude Opus 5.5)

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 1 | Übergabe meldete S1-Punkte als „erfüllt“, obwohl nur die Syntax geprüft war. Davon falsch: Anker „Most videos deserve 5-6“ noch drin; `stimmen.stimme(skript_note=…)` aufgerufen, Parameter fehlte (jeder Try-AI-Lauf wäre abgestürzt); `autor_modell` nie übergeben (Prüfung wirkungslos); Duplikat-Kennzeichen erst NACH dem Upload; Lock in `anstoss.ps1` fehlte; Fehler-Slot ohne Exit ≠ 0 | „Syntax OK“ als Beleg gewertet, kein Lauf | Status nur „getestet“ mit gezeigter Ausgabe; sonst „geschrieben-ungetestet“ oder „blockiert“. Jeder Punkt mit Datei:Zeile | `_HANDOVER.md`-Format, `_tmp/test_s1_offline.py` (24 Prüfungen) |
| 2 | Kaputte Zeichen in `tryai_tricks._kurz` (`•` → `â€¢`, `…` → `â€¦`): Aufzählungszeichen wurden nicht mehr entfernt, Kürzung endete mit Zeichensalat im Prompt | vermutlich: Datei in der Vorsession mit falscher Kodierung (cp1252) gelesen und als UTF-8 geschrieben (nicht mehr nachweisbar) | Python-Dateien nur mit `encoding="utf-8"` lesen/schreiben; vor Commit `git diff` auf `Ã`/`â€` prüfen | Fix + Test in `_tmp/test_s1_offline.py` |
| 3 | Übergabe behauptete, Trockenlauf und Duplikat-Test seien blockiert (FreeLLM/Secrets fehlen) – beides war vorhanden | Voraussetzungen nicht geprüft | Vor „blockiert“: Dienst anpingen (`curl` auf Port) und Keys nur auf **Vorhandensein** prüfen (nie Wert ausgeben) | dieser Eintrag |
| 4 | Eigener Fehler: Trockenlauf mit ungültigem Zernio-Key (Schutz gegen Posten) → `lernen.py` schrieb `zahlen.json` mit 0 Videos | `lernen.holen()` brach bei HTTP ≠ 200 still ab und lieferte `[]`; `main()` überschrieb damit die echten Zahlen (gleiches Risiko in der Cloud bei abgelaufenem Key) | API-Fehler nie als „keine Daten“ speichern: Ausnahme werfen, Datei bleibt. Trockenläufe nur auf committetem Stand, danach Zustandsdateien per `git checkout` zurück | `lernen.py:holen()` wirft jetzt `RuntimeError`; Dateien aus git wiederhergestellt |
| 5 | Sperre nur in einem von drei Bauwegen als echte Umbau-Schleife (Echoes ohne Kritik an den Autor, Try AI nur 2 Runden) | Schleife dreimal von Hand kopiert | Gemeinsame Logik einmal als Funktion, alle Wege nutzen sie | `kritiker_video.umbau_schleife()` + `sperre_pruefen()` |
| 6 | Tageslimit ElevenLabs schrumpfte im Tagesverlauf | Formel nahm den schon um den Tagesverbrauch verringerten Rest | Tageslimit = (Rest zu Tagesbeginn − Reserve) / Tage bis Reset | `elevenlabs.tagesbudget()` + Test |
