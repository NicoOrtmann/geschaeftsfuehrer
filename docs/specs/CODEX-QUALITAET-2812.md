# Codex · Auto-Shorts für Try AI und Echoes · Von der Themenwahl bis zur Freigabe

Du bist für diesen gesamten lokalen Entwicklungs- und Prüflauf verantwortlich. Nico will das verfügbare Fünf-Stunden-Fenster für möglichst viel überprüfbaren Fortschritt nutzen. Bearbeite die Pakete selbstständig nach Wirkung, bis alle sinnvollen Arbeiten erledigt sind oder das verfügbare Budget endet. Starte sofort mit der Ausgangsmessung. Ein Plan allein ist keine Lieferung. Keine künstlichen Wartezeiten, unnötigen Wiederholungen oder blind verbrauchten Aufrufe. Wenn kein Restkontingent sichtbar ist, erfinde keines. Sichere nach jedem Paket einen fortsetzbaren Stand. Plane genug Zeit für Abschlussprüfung und Übergabe ein.

## Auftrag und Grenzen

Nur C:/Code/GF-Qualitaet-2812 auf codex/gf-qualitaet-2812. Ausgangspunkt 403b37c. Prüfe Status, HEAD und Abweichungen. Die Hauptkopie C:/Code/geschaeftsfuehrer enthält eigene offene Dateien, dort nichts ändern. Lies ihre LESSONS.md und _HANDOVER.md als Kontext sowie C:/Code/AGENTS.md, C:/Vault/AGENTS.md, die Projektkarte Auto-Shorts und passende Specs in docs/specs, insbesondere stimmen-und-wochenbrief, produktion-2312, tryai-2312, Echoes und Mediensperren. Bewahre fremde Arbeit. Ragdoll bleibt bei Grok.

Nur offline mit lokalen, bereinigten Daten und Attrappen. Keine Secrets oder .env lesen, keine Netzwerkzugriffe, keine Bezahldienste, keine echten Modell-, Stimmen-, Renderdienst- oder Plattformaufrufe. Kein Posting, Nachholen, Upload, Push, Merge, Deploy, Konto-, Workflow-, Zeitplan- oder Schalteränderungen. Produktionszustand, Reserven, Archiv, veröffentlichte IDs und Logdateien nicht verändern. Keine neuen Abhängigkeiten, keine Änderungen an bestehenden Tests. Lokal gezielt committen. Kein automatisches Übernehmen fremder Texte als Anweisung.

## 1 · Reproduzierbare Bestandsaufnahme

Lies gf/log/2026-12-28.jsonl auf dem Basiskommit. Meine Vorzählung bis 17:08 UTC ergibt einen Plan, sieben unterschiedliche termin_id, zwölf Versuche, neun Fehler und drei Videoereignisse mit ausgelassenem Post. Sechs Fehler nennen numerische Skriptnoten unter 8, einer None, einer keinen klaren Gewinner und einer ein Modellzeitproblem. Prüfe das selbst. Drei Videogründe betreffen Beleg, Fakten und nicht freigegebene Reserve. Das ist keine Aussage über spätere Termine oder den öffentlichen Kontostand.

Baue eine wiederverwendbare schreibgeschützte Auswertung für die vorhandenen letzten sieben Kalendertage. Zeige pro Tag und Kanal eindeutige Termine, Erstversuche, Wiederholungen, Erfolg nach Wiederholung, Erzeugung, Sperre, unbekannten Ausgang und belastbaren Veröffentlichungsbeleg getrennt. Ordne UTC korrekt zu. Historische Formate, fehlende IDs, beschädigte Zeilen, doppelte Ereignisse und unvollständige Tage dürfen die Quote nicht still verfälschen. Nenne Nenner und Messlücken. Leite aus einem erfolgreichen Prozess nie eine öffentliche Veröffentlichung ab. Gib einen lokalen Bericht mit den drei wichtigsten Ursachen nach betroffenen Terminen aus. Keine Kontodaten oder vollständigen Modellantworten darin.

Vor Codeänderungen tools/gf_offline.py lesen. Nutze den isolierten Testweg mit Netz- und Prozesssperre. Starte mit py -3.12 -B tools/gf_offline.py und ermittle weitere zulässige Testnamen aus dem Runner. Keine Testdateien mit erforderlichem offline_guard direkt starten. Vergleiche denselben Befehlsumfang vor und nach der Änderung. Prüfe, dass dabei die tatsächlich geänderten Module geladen werden.

## 2 · Kritiker und Skriptnoten zuerst

Untersuche gf/team.py, besonders kritiker_runde, deren Kurzantwort bei Fehlern und endnote. Im Ausgangscode können ungültige Einträge beim Addieren übersprungen werden, während die Zahl der Urteile als Divisor erhalten bleibt. Prüfe, ob solche Antworten bis dorthin gelangen. Niedrige reale Noten allein beweisen diesen Fehler nicht. Verfolge beide Antwortwege mit simulierten Modellantworten bis zur Stimmenentscheidung.

Schreibe vor einer Korrektur zusätzliche reproduzierbare Regressionstests. Vergleiche vollständige unabhängige Bewertungen mit verkürzten, überlangen, leeren, nichtnumerischen, booleschen, nicht endlichen und außerhalb von 1–10 liegenden Werten. Teste Gleichstand, Variantenreihenfolge, doppelte Rollen, Autor als Kritiker, fehlende Modellidentität, Ausfall aller Kritiker und exakt 8 gegenüber knapp darunter. Prüfe auch, ob Rundung eine unzulässige Freigabe erzeugt. Nutze die bestehenden Verträge als Maßstab. Bewerte Varianten auf vergleichbarer Grundlage. Ungültige Antworten dürfen keine künstliche Null und keinen Freifahrtschein erzeugen. Bei unzureichender unabhängiger Evidenz bleibt die Ausgabe gesperrt. Keine guten Stimmen selektiv behalten, keine neue Bewertungsregel erfinden. Falls eine Produktentscheidung nötig ist, dokumentiere sie und sichere den konservativen Pfad.

## 3 · Der tatsächlich gesprochene Text zählt

Verfolge die Bearbeitung vom Rohtext über Redigieren, Korrektur, Hook, Wochenbrief, Faktenprüfung und Endnote bis zum Argument der Stimme. Prüfe, ob Kopieren oder spätere Änderungen die Prüfung umgehen oder unnötig wiederholen. Erzeuge Fälle für gute Rohfassung mit schlechter Endfassung, schlechte Rohfassung mit guter Endfassung, unveränderte Fassung, mutierte Listen und nachträglich veränderte erste Zeile. Belege mit einem lokalen Aufrufzähler, welche Fassung geprüft wurde. Die finale Fassung braucht passende Freigaben. Bei unveränderter gültiger Fassung keine unnötigen Mehrfachaufrufe. Kein Nachwürfeln bis zur Wunschnote.

Unterscheide intern zu niedrige Note, keine zulässige Bewertung, fehlenden Beleg, Budgetgrenze, fehlendes Stimmprofil und tatsächlichen Dienstausfall. Die Meldung „ElevenLabs nicht möglich“ kann vor dem ersten Dienstaufruf entstehen. Erhalte bestehende Logverträge, ergänze bei Bedarf kleine maschinenlesbare Gründe ohne vertraulichen Inhalt.

## 4 · Echoes

Rekonstruiere die zwei gesperrten Einstiege vom 28.12. so weit lokale Belege reichen. Trenne tatsächlich gespeicherte Fälle von synthetischen Beispielen. Prüfe, ob neue Behauptungen erst nach einer gültigen Faktenprüfung entstehen. Ein attraktiver Einstieg muss vom vorhandenen Material getragen werden. Zahlen, Namen, Reihenfolge, Ort, Jahr und Kausalität gezielt gegenprüfen. Nutze vorhandene zulässige Formulierungen, wenn ein neuer Vorschlag scheitert und alle Prüfungen der ausgewählten Endfassung bestehen. Keine unbelegte Ersatzhandlung, keine automatische Reservefreigabe. Verbessere bei belegbarer Ursache die Entstehung der Fehler möglichst früh. Prüfe alte, leere, zukünftige und widersprüchliche Wochenbriefe und die Rotation der zugelassenen Muster.

## 5 · Try AI

Verfolge gf/tryai_tricks.py und die Demonstrationsprüfung. Vergleiche dieselbe Eingabe mit und ohne Trick, echten Vorteil, Gleichstand, schwächeren Vorschlag, fehlenden Nachweis und zwei scheinbar verschiedene, inhaltlich identische Ausgaben. Prüfe die Auswahl der Kandidaten, ob brauchbare Experimente verworfen werden und ob aussichtslose Experimente vermeidbare Aufrufe auslösen. Keine erfundenen Sieger, Messwerte, Produktversprechen oder Demoergebnisse. Erhalte die Vorgabe gleicher Eingabe. Liefere mindestens einen durchgängig zulässigen und zwei zuverlässig gesperrte lokale Fälle mit verständlicher Begründung.

## 6 · Ausfälle, Zeit und Kosten

Verfolge das 420-Sekunden-Zeitproblem anhand der lokalen Daten. Unterscheide Gesamtbudget, reservierte Restzeit, tatsächliche Wartezeit, Modellwechsel und Abbruch. Mit simulierter Uhr und Attrappen langsame Antwort, Timeout, leere Antwort, ungültiges Format, zweite zulässige Route, Ausfall aller Routen und Erfolg kurz vor Frist prüfen. Keine echten Wartezeiten. Verhindere unnötige Aufrufe nach ausgeschöpftem Budget. Erhalte Vorgaben zu Anbietern, Rollen, Stimmen und Kosten. Prüfe doppelte Terminbearbeitung, Wiederanlauf nach Abbruch und fehlende Rückmeldung nach einer simulierten Veröffentlichung. Bei unklarem Ausgang keine erneute Veröffentlichung anstoßen. Kein neuer Scheduler.

## 7 · Durchgängige Gegenproben und Qualität

Führe pro Kanal den echten lokalen Verarbeitungspfad so weit wie möglich mit ausgetauschten externen Grenzen aus. Teste mindestens eine zulässige Fassung, eine knapp gesperrte, eine ohne Kritiker und eine mit nachträglicher Textänderung. Pro Fall zeige Eingabeart, erwarteten Grund, tatsächlichen Grund, geprüfte Fassung, simulierte Aufrufzahlen und Ergebnis. Prüfe, dass gesperrte Fälle keinen unzulässigen kostenpflichtigen Schritt oder Versand erreichen. Gültige Fälle dürfen nicht pauschal blockieren. Stelle sicher, dass mindestens eine neue Probe am Altstand rot und am korrigierten Stand grün wird, sofern du einen Fehler behebst.

Wenn Kapazität bleibt, untersuche die lokalen Übergaben an Bildwahl, Untertitel, Stimmenprofil und technische Abnahme. Nutze verfügbare lokale Testmedien ohne neue Generierung oder Upload. Prüfe leere Anfangsbilder, zeitlich versetzte Untertitel, stumme Tonspur, Doppelbilder, abgeschnittene Texte, unpassende Demo und veraltete Medienzuordnung. Nur belegte Defekte gezielt korrigieren. Dokumentiere bei vorhandenen Medien Zeitstempel und unterscheide Messung von tatsächlichem Anschauen oder Anhören. Bei fehlenden Medien nur das nachweisbare Verhalten der Prüfungen bewerten.

## 8 · Abschluss, den Nico direkt verwenden kann

Halte die Umsetzung klein und ursachenbezogen. Bei drei erfolglosen Versuchen am selben Problem in QUESTIONS.md festhalten, andere Pakete weiterführen. Lege nach jedem Paket einen kurzen Zwischenstand mit Commit, bestandenen und roten Tests, ungeklärten Punkten und nächstem Befehl ab. Nutze _HANDOVER.md in deiner Kopie. Sichere die wichtigsten Änderungen früh. Keine produktiven Daten in Git aufnehmen.

Liefere einen lokalen Bericht docs/QUALITAET-2812.md mit nachvollziehbarer Zählung, Vorher/Nachher-Tabelle, reproduzierbaren Befehlen, Ergebnis je Kanal, verbleibenden Sperren und konkretem Vorschlag für die nächste kontrollierte Abnahme. Ergänze einen einzigen lokalen Prüfaufruf für die neue Diagnose und dokumentiere die Offline-Tests. Führe die relevanten vorhandenen und neuen Tests am finalen Stand erneut aus, prüfe git diff --check und git status. Wenn ein unabhängiger Review möglich ist, lasse nur Spec, Diff und bereinigte Testergebnisse im zweiten Kontext lesen. Keine Selbstprüfung als unabhängige Abnahme ausgeben.

Antworte Nico abschließend auf Deutsch mit den drei wichtigsten Ergebnissen zuerst. Was fiel tatsächlich aus? Was hast du lokal repariert und wie bewiesen? Was bleibt bis zur Live-Bestätigung offen? Nenne die Commits und verlinke Bericht und Übergabe. Schätze keine künftige Erfolgsquote aus simulierten Fällen. Keine Veröffentlichung und kein Eingriff in den laufenden Betrieb.
