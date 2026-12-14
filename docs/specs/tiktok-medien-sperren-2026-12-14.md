# TikTok · Bildauswahl und gemessene Laufzeit

Basis `bbdd6a7`. Echoes 12:07 bestand den Vorcheck und lud nur zwei echte Bilder. Try AI 10:37 zeigte nach 30,0 s bis zum Ende (34,6 s) denselben CTA. Try AI 13:37 wurde bei 51,6 s Sprachdauer inklusive Nachlauf gesperrt. Die Grenzen bleiben bei 20–45 s, maximal 4 s je Einstellung und erstem Wechsel bis 2 s.

- Echoes behält die vorgeprüften Kandidaten für die Bildregie. Commons-Suchtreffer brauchen einen konkreten Bezug zum Ereignis beziehungsweise zur gesprochenen Zeile. Freie Lizenzen und identische Dateikennungen werden vorgezählt. Lädt die Zeilenauswahl zu wenige Bilder, ergänzt ausschließlich der zum Ereignis gehörende Pool. Bilder außerhalb des Zeitfensters bleiben ausgeschlossen. Vor dem Render müssen mindestens sechs verschiedene echte Bilder im Schnitt sichtbar sein.
- Try AI behält Hook, beide echten Antworten und den Keyword-CTA. Eine exakt wiederholte vorletzte CTA-Zeile entfällt samt Beat. Überlange Sprachfassungen werden anhand der gemessenen Sprachdatei und Wortzeiten einmal mit maximal Faktor 1,18 ohne Tonhöhenänderung gestrafft. Wortzeiten werden mitgeführt, eine weiterhin zu lange Fassung wird gesperrt. Kürzere Fassungen bleiben unverändert.
- Der Keyword-CTA erhält einen zweiten visuellen Zustand nach 2,4 s und bleibt lesbar. Die harte Render-Prüfung bleibt maßgeblich.
- Gemini-TTS wiederholt 4xx nicht im selben Aufruf. Bei vorübergehenden Transportfehlern gilt ein kurzes gemeinsames Zeitbudget. Der Textpfad hält ein Budget für Gemini sowohl hinter FreeLLMAPI als auch hinter Pollinations frei.

Abnahme mit den bestehenden S1–S3-Suiten, den gezielten Fehlerproben, dem tatsächlichen GitHub-Artefakt von 10:37 und Renderprüfung nach Korrektur. Keine neuen Abhängigkeiten oder Produktions-Workflows.
