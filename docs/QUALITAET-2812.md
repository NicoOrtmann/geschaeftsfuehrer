# Auto-Shorts · Ausfälle und Qualität vom 22. bis 28. Dezember 2026

**Lokale Abnahme am 29.12.2026 · Code `2cde965` · Daten `403b37c` bis 28.12., 17:08 UTC**

1. **38 von 56 geplanten Terminen endeten gesperrt, 14 mit Fehler, drei als Test. Einer liegt nach dem Datenstand.** Die Protokolle enthalten keine bestätigte öffentliche Veröffentlichung. Der Kontostand wurde nicht abgefragt.
2. **Die häufigsten Hürden waren die Notenschranke bei 18 Terminen, fehlende Modellantworten bei 14 und zu wenige Archivbilder bei neun.** Gründe können sich pro Termin überschneiden. „ElevenLabs nicht möglich“ kann bereits vor dem ersten Aufruf entstehen.
3. **Fünf unzulässige Fassungen erreichten auf `403b37c` die Versandattrappe. Alle fünf stoppen jetzt vor der Stimme.** Im gleichen Vergleich kamen beide zulässigen Fassungen weiterhin durch. Echte Noten, Sprachqualität, Plattformannahme und künftige Erfolgsquote lassen sich daraus nicht ableiten.

## Was tatsächlich ausfiel

| Kanal | Soll | beobachtet | Versuche | davon Wiederholungen | Bauordner | gesperrt | Fehler | Test | offen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Echoes | 28 | 28 | 39 | 11 | 3 | 23 | 5 | 0 | 0 |
| Try AI | 28 | 27 | 48 | 21 | 15 | 15 | 9 | 3 | 1 |

Das Soll enthält sieben Echoes-Reserven. Sechs davon waren gesperrt, eine endete mit Fehler. Ein Bauordner ist ein Zwischenstand, der auch bei späterer Sperre zählt. Von 32 Wiederholungen an 24 Terminen waren fünf Neustarts. Acht Termine erhielten erst im Folgeversuch einen Ordner. Sieben davon blieben gesperrt, einer war ein Test.

| Häufigster Grund | Echoes | Try AI | Einordnung |
|---|---:|---:|---|
| Notenschranke | 5 | 13 | 20 Ereignisse an 18 Terminen. Bei 14 gesperrten Terminen steht `edge` mit `skript_note_unter_8` hinter der Sammelmeldung zur Tonabnahme. Bei vier weiteren Terminen liegen sechs Zahlenwerte vor. |
| Textmodell nicht erreichbar | 4 | 10 | 21 Ereignisse. 19 an 13 Terminen enthalten die 420-Sekunden-Angabe. |
| Zu wenige Archivbilder | 9 | 0 | Neun Sperren. Die Themenwahl erhält den Bildbedarf jetzt früher. Der Mindestbestand bleibt gleich. |

Bei der Notenschranke ist **18 eine Zahl betroffener Termine, keine Zahl gemessener schlechter Noten**. Die alte `stimmen.stimme` setzte auch bei `None` den Grund `skript_note_unter_8`. Bei insgesamt 17 Terminen mit dem historischen Ersatzstimmen-Kennzeichen fehlen die konkreten Noten im Ereignis. 14 davon endeten mit dem zugehörigen Sammelgrund, die drei übrigen sind in dieser Ursachenzeile nicht mitgezählt. Am 28.12. taucht `None` ausdrücklich auch als separater Fehler auf.

### Einzelprüfung des 28.12.

`git show 403b37c:gf/log/2026-12-28.jsonl` wurde lokal ausgewertet. Ein Plan, sieben Termin-IDs und zwölf Versuche bestätigen die Vorzählung. Von neun Fehlern nennen sechs eine Zahl von 3,0 bis 5,5 unter der Grenze 8, einer `None`, einer keinen klaren Experimentsieger und einer das Modellbudget. Die drei Videoereignisse melden „ausgelassen“ ohne Bauordner. Um 09:03 UTC fehlte der Beleg zum Einstieg, um 14:26 scheiterte die Faktenprüfung, um 17:08 fehlte die Reservefreigabe. Der Try-AI-Termin 18:37 UTC liegt außerhalb dieses Ausschnitts.

## Sieben Tage bis 2026-12-28 · geplante Termine in UTC
| Tag / Kanal | Soll | IDs | Erst | Wdh | Wdh-IDs | Bau | Bau nach Wdh | Frei nach Wdh | Test | Fehler | Sperre | Offen | Gemeldet | Belegt |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-22 Echoes | 4 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| 2026-12-22 Try AI | 4 | 4 | 4 | 2 | 2 | 1 | 0 | 0 | 0 | 2 | 2 | 0 | 0 | 0 |
| 2026-12-23 Echoes | 4 | 4 | 4 | 7 | 3 | 0 | 0 | 0 | 0 | 2 | 2 | 0 | 0 | 0 |
| 2026-12-23 Try AI | 4 | 4 | 4 | 7 | 3 | 2 | 2 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-24 Echoes | 4 | 4 | 4 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| 2026-12-24 Try AI | 4 | 4 | 4 | 2 | 2 | 4 | 2 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| 2026-12-25 Echoes | 4 | 4 | 4 | 1 | 1 | 2 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-25 Try AI | 4 | 4 | 4 | 2 | 2 | 3 | 1 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-26 Echoes | 4 | 4 | 4 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-26 Try AI | 4 | 4 | 4 | 3 | 3 | 2 | 2 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-27 Echoes | 4 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| 2026-12-27 Try AI | 4 | 4 | 4 | 2 | 2 | 3 | 1 | 1 | 3 | 1 | 0 | 0 | 0 | 0 |
| 2026-12-28 Echoes | 4 | 4 | 4 | 2 | 2 | 0 | 0 | 0 | 0 | 1 | 3 | 0 | 0 | 0 |
| 2026-12-28 Try AI | 4 | 3 | 3 | 3 | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 1 | 0 | 0 |
| Summe | 56 | 55 | 55 | 32 | 24 | 18 | 8 | 1 | 3 | 14 | 38 | 1 | 0 | 0 |

Soll nach aktuellem Takt inkl. Echoes-Reserve. UTC aus Berliner Planzeit mit Offset und Termin-ID.
Erst = erster Versuch je Termin. Wdh enthält Neustarts. Wdh-IDs zählt betroffene Termine.
Bau = Termin mit Ordnernachweis, auch bei späterer Sperre. Bau nach Wdh = erst im Folgeversuch.
Frei nach Wdh = davon ungesperrter Test oder Postmeldung, ggf. öffentlich bestätigt.
Test bis Belegt sind disjunkte Ausgänge. Belegt verlangt positive Bestätigung und Plattformbeleg.
Offen umfasst fehlende Termine. Keine Hochrechnung, Konflikte ohne Versuchswertung.
Davon Reserve · Sperre 6, Fehler 1
Ereignisse mit Zuordnung · 44 Fehler, 43 Videoereignisse

Die Diagnose rekonstruiert das Soll nach dem lokalen Takt. Lauf-ID und Versuchsnummer unterscheiden Wiederholungen. Identische Zeilen zählen einmal. Konflikte, defekte Zeilen, Altformate ohne gültige Zuordnung und Lücken werden gesondert angezeigt. Widersprüchliche Ausgänge und fehlende Versuche bleiben offen. Veröffentlichungsnachweis verlangt positive Bestätigung und einen Plattformbeleg. Das Programm prüft keine Konten. Ohne `--bis` endet der Zeitraum beim jüngsten datierten lokalen Log.

## Reale Ursachen entlang der Verarbeitung

### Was die Kritiker wirklich sagten

Die Untersuchung nutzte 49 unterschiedliche gespeicherte Stände von `gf/team_fehler.json` aus dem Siebentagesfenster. Das sind Momentaufnahmen. Der nächste Versuch kann den vorherigen überschreiben. Zuordnung über Zustandscommit und Uhrzeit, kein lückenloser Schlüssel je Einzelantwort. Am 28.12. wurden die Stände `e11b013`, `d7197ae`, `a02b7c3`, `8f428df`, `37ee8f3` und `54a7e1e` abgeglichen.

- Von 75 auswertbaren Echoes-Listen hatten 72 die erwartete Länge. Drei enthielten jeweils zehn Einträge für eine Variante (`a6a5147` und `ac8c087`). Keine dieser Listen war zu kurz. Der Divisorfehler ist mit Attrappen belegt. Für die schlechten Noten am 28.12. gibt es keinen Nachweis künstlicher Nullen.
- Johnstown um 11:25 liefert den konkreten Gegenbeleg. Zwei zulässige Rollen gaben 3 und 4, zwei weitere Antworten stammten vom Autorenmodell. Das ergibt 3,5. Verschiedene Rollen dürfen weiterhin denselben vom Autor unabhängigen Modelltyp verwenden. Es wurde kein neues Quorum eingeführt.
- Die alte Addition konnte Werte überspringen, obwohl die zugehörigen Urteile im Teiler blieben. Die Lang- und Kurzantworten laufen jetzt durch dieselbe Prüfung. Eine Rolle liefert höchstens eine vollständige Liste mit genau einem endlichen Zahlenwert von 1 bis 10 pro Variante. Boolesche Werte, nicht zuordenbare Identitäten und Autorenstimmen tragen keine Note bei. Ein unbrauchbares unabhängiges Urteil darf nicht durch Auswahl der guten Stimmen verschwinden. Ohne tragfähige Basis bleibt die Note offen. Bei Gleichstand bleibt die erste Variante vorn. Die Grenze 8 gilt vor jeder Anzeigerundung.
- Von 26 numerischen Try-AI-Antworten stimmten sechs Modellidentitäten mit dem Skriptautor überein. Das belegt keine sechsmalige Annahme. Der Stand 15:59 enthält zwei Bewertungen vom Autorenmodell und passt zu `None`. Um 09:51 passt die 4 zum ursprünglichen Autorvergleich, das Modell hatte aber den späteren Einstieg geschrieben. Frühere und aktuelle Textautoren werden ausgeschlossen.

### Echoes und die zwei gesperrten Einstiege

Die von Claude dokumentierte Auswertung fand in 15 gescheiterten Skriptläufen dieselbe Auswahl `liste`, `warnung`, `frage`. Gelernte Regeln bevorzugten Zahlen und lehnten Fragen ab. Die Rotation sperrte unter anderem `zahl`. Das erklärt den Konflikt. Sein Anteil an den Gesamtausfällen ist nicht messbar. Die Sperren werden den Rollen gemeinsam genannt, belegbare Typen haben Vorrang. Die Kritik erhält keine Anweisung, Punkte zu erlassen.

| Zeit UTC und Stand | Gespeicherter Verlauf | Befund |
|---|---|---|
| 09:03 · Overtoun Bridge · `e11b013` | Von der Zahl gesprungener Hunde zur Warnung „Never let dogs jump Overtoun Bridge!“ | Für die neue Formulierung fehlte der Beleg. Die historische Zahl wurde hier nicht extern verifiziert. |
| 11:25 · Johnstown · `a02b7c3` | Von der Opferzahl zur Frage nach dem Wasservolumen | Eine direkte Frage wurde ausdrücklich kritisiert. Endnote 3,5. |
| 14:26 · Waratah · `37ee8f3` | Auf das Verschwinden folgten eine Warnung zum Funkgerät und eine Passagierfrage. | Die erste Prüfung lieferte `{}`. Später wurde die Behauptung über sieben wasserdichte Abteilungen in Zeile mit Index 4 beanstandet. Die Meldung schrieb den Fehler fälschlich dem neuen Einstieg zu. |

Unter 34 gespeicherten Faktenantworten waren 30 formal passend, einmal `{}`, einmal eine unlesbare Antwort mit Folgeversuch und zweimal abgeschnittenes Material. Ein vorhandenes, formal gültiges Feld allein garantiert keine wahre Aussage.

Wörtlich belegte Einstiege brauchen keinen zusätzlichen Modellaufruf. Für Umstellungen reicht eine Sammlung passender Wörter nicht. Die vorhandene Belegprüfung muss eine passende Originalstelle liefern. Synthetische Gegenproben mit Kapitänin Ada verändern Name, Ort, Jahr, Zahl, Reihenfolge, Ursache oder vertauschen die Handelnden. Alle sieben scheitern ohne tragfähigen Beleg. Die zulässige Umstellung mit echtem Quellenausschnitt bleibt möglich. Diese Fälle sind keine Rekonstruktionen realer Unglücke.

Scheitert ein neuer Einstieg, kommen höchstens drei vorhandene Kandidaten mit denselben Prüfungen infrage. Der Korrektor darf nur markierte Zeilen ändern. Ein unveränderter Wortlaut erhält pro Bau und Quelle nur ein Faktenurteil, auch auf dem Rückweg über Ersatz und Schluss. Eine nachträgliche Änderung braucht passende Belege und Bewertung. Leere, alte, künftige oder widersprüchliche Wochenbriefe erzeugen keine zusätzliche Vorgabe. Die Reserve bleibt gesperrt, solange die Freigabe fehlt.

### Try AI und der sichtbare Vorteil

In sieben von elf gespeicherten Ehrlichkeitsprüfungen wurden Probleme gemeldet. Die frühere Auswertung von Claude fand auch unbelegte Umfragen und Report-Verweise. Die Rotation forderte einen Belegtyp ohne vorhandenes Quellenmaterial. Diese Vorgabe entfällt. Der Kritiker kennt den Einstieg und bewertet den vorgelegten Sprechertext. Warum um 12:40 UTC kein Experiment gewann, lässt sich nach dem Folgeversuch nicht mehr sicher rekonstruieren.

**Zulässige Probe.** Der Auftrag lautet in beiden Antworten, ab 17 Uhr 45 Minuten Mathe und Englisch mit Pause zu planen. B erhält zusätzlich die Anweisung, Anfang und Ende jedes Schritts tabellarisch zu zeigen. A erwähnt die Pause ohne Uhrzeit. B zeigt sie von 17:20 bis 17:25. Der simulierte Richter bestätigt vollständige Bearbeitung und diesen Vorteil. Die Szene verwendet die beiden tatsächlichen Testantworten vor der Schlusskarte.

**Gegenproben.** Gleichstand, schwächere Antwort, bloße Formatänderung, identischer sichtbarer Anfang und fehlender Nachweis erzeugen keinen Gewinner. Ein unbelegter Sprechertext scheitert auch bei positivem Experiment. Drei zu kurze A-Antworten sparen im Prüffall alle drei B-Aufrufe und die Richteraufrufe. Doppelte Vorschläge verdrängen keine neue Idee. Der Text einer Karte darf aus „nicht 100% kostenlos“ kein Versprechen machen. Einzelne semantische Widersprüche über mehrere Zeilen hinweg bleiben eine Grenze der lokalen Prüfung.

### Zeit, Kosten, Wiederanlauf

- **420 Sekunden gelten je `auto.llm` über beide Durchgänge.** Sie sind keine gemessene Wartezeit des gesamten Termins. Zwölf Fehlermeldungen an sieben Terminen verbinden die Budgetangabe mit Gemini 429 und NVIDIA-Hinweisen. Einzelne Anbieterzeiten und reale Kosten fehlen in den Daten.
- Bei vollem Budget und beiden Ausweichwegen können 90 plus 80 Sekunden reserviert sein. Unter acht Sekunden verfügbarem Rest startet kein weiterer Aufruf. Eine leere oder strukturell unbrauchbare Antwort erlaubt den nächsten geeigneten Weg. Die einmalige 60-Sekunden-Pause bei passenden Ausfällen geht vom selben Budget ab. Eine bereits laufende Socket-Leseoperation kann die Frist überschreiten.
- Mit simulierter Uhr erfolgte im Reservefall der Wechsel bei 250 Sekunden. Nach 400 Sekunden waren 20 übrig. 419,99 Sekunden waren rechtzeitig, 420 nicht. Auch verspätete Pausen, ungültiges Format, zweite Route und Totalausfall wurden geprüft. Anbieter, Stimmen, Kontingente und Grenzwerte blieben unverändert. Keine realen Kosten hochgerechnet.
- **Unklare Versandantworten sperren weitere Versuche.** Dazu gehören Timeout, Abbruch nach dem Marker sowie HTTP 402/429 ohne eindeutige Bestätigung. `publishing` mit gültiger ID zählt als Annahme, nicht als öffentlicher Nachweis. Nur ein eindeutig zugeordneter Bauordner darf weitergegeben werden. Die lokale Dateisperre umfasst Lesen, Prüfen und Ersetzen des Markers. Konkurrenz wurde verschachtelt im selben Prozess getestet. Ein verteilter Schutz für getrennte CI-Kopien ist damit nicht bewiesen.

## Was sich im direkten Vergleich geändert hat

Die lokale Gegenprobe verwendet den Produktionscode von `403b37c` in einer gesonderten Prüfkopie und dieselben neuen Tests mit dem reparierten Offline-Runner. Gegenprüfung am Code `2cde965`. Keine Änderung der alten Tests. Der Vergleich prüft das Verhalten des Produktionspfads unabhängig von fehlenden Testdateien des alten Runners.

| Paket | Vorher | Jetzt | Commits und Tests |
|---|---|---|---|
| 1 Diagnose | Fehlende Trennung von Ereignissen und Terminen, Sammelfehler | UTC, Wiederanlauf, Konflikte, Reserve und Nachweise getrennt | `c49c8e6` `6891290` `c2e991b` · `q28_diagnose` |
| 2 Noten | Ungültiger Teiler und Aufrundung von 7,975 auf 8 | Gleiche vollständige Grundlage für alle Varianten, rohe Grenze | `6360abb` `2cf982f` `ecccd27` · `q28_noten` |
| 3 Endfassung | Nachträgliche Änderungen erreichbar, mehrfaches Bewerten gleicher Texte | Fassung von der Korrektur bis zum Stimmenargument gebunden, getrennte Fehlergründe | `5824337` `082b6a9` `411fade` `99a8b31` · `q28_text` `q28_bindung` |
| 4 Echoes | Widersprüchliche Vorgaben, leere Prüfung akzeptiert | Gemeinsamer Rahmen, belastbare Belegstellen, korrigierte oder bereits vorhandene Fassung erneut abgesichert | `082b6a9` `411fade` `99a8b31` · `q28_echoes` `q28_beleggrenzen` |
| 5 Try AI | Doppelte Experimente, keine sichtbare Verbesserung, beliebige Bildaussagen | Identische Aufgabe, Nachweis des Vorteils, beide Antworten sichtbar, vollständige Beschriftung | `9fb17ec` `adbb9d9` `9674fb7` `6bb6190` `99a8b31` `55156a2` · `q28_trick` `q28_tryai_kritik` `q28_bildtext` |
| 6 Zeit und Termine | Späte Treffer, unklarer Versand erneut möglich | Frist über Runden, passende Alternativen, lokaler Marker vor Versand | `0900976` `a5b562c` `2cf982f` `99a8b31` · `q28_budget` `q28_termine` `q28_review` |
| 7 Durchlauf und Medien | Fremdes Porträt, Satzgrenzen überlaufen, Wortzeiten nicht verglichen | Bezug zum Motiv, Satzgrenzen, Abgleich Cover und Wortzeiten, geschlossene Archivdateien | `3371fe6` `9674fb7` `411fade` `2cde965` · `q28_durchgang` `q28_bild_thema` `q28_archiv` |
| 8 Übergabe | Getrennte Zwischenstände | Gemeinsamer Bericht, reproduzierbare Prüfungen, Grenzen und offene Frage | [Übergabe](uebergabe-2812.md) · [Prüfgrenze](../QUESTIONS.md) |

Im bestehenden Zweig liegen auch Beiträge von Claude Code. Dazu zählen die Echoes-Rotation, Teile der Faktenprüfung, Try-AI-Kritik, Bildzuordnung, Untertitel, Durchgangsprobe und frühere Reviews. Claude sicherte zwischenzeitlich auch die Codex-Änderungen in `5824337` und `a5b562c`. Den zweiten Stand nur zusammen mit `2cf982f` beurteilen, da erst diese Korrektur die reguläre Annahme mit `publishing` berücksichtigt.

### Durchgehende Prüfungen beider Kanäle

`tests/test_q28_durchgang.py` startet bei `gf.produziere`. Die Themenwahl und das Material sind fest vorgegeben. Modell, Stimme, Bilder, Renderprozess, Plattform und Zustandssicherung sind ersetzt. Im Testprozess simuliert die Schalterattrappe einen Versand. Sie erreicht kein echtes Konto. Der Echoes-Brand in Eldham und der Try-AI-Lernplan sind Testdaten.

Am Altstand scheiterten neun von zwölf Testmethoden, davon fünf mit unzulässigem simuliertem Versand. Bei den Beleggrenzen scheiterten zusätzlich zwölf Teilprüfungen in sechs Methoden. Die folgenden Werte sind Aufrufe der Attrappen einschließlich Wiederholungen. **Fett** markiert die fünf früheren Fehlfreigaben.

| Kanal und Eingabe | Alt · Text / Stimme / Versand | Soll → Ist | Geprüfte Fassung | Text · Kritik · Fakten · Bilder | Stimme · Render · Upload · Versand | Ausgang |
|---|---|---|---|---|---|---|
| Echoes · zulässige Fassung | 12 / 1 / 1 | Annahme → angenommen | Endtext = gesprochen | 12 · 4 · 1 · 7 | 1 · 1 · 1 · 1 | simuliert gepostet |
| Echoes · nur Autorenmodell als Kritiker | 22 / 0 / 0 | skript_note_fehlt → skript_note_fehlt | Ohne unabhängige Note | 18 · 8 · 2 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Echoes · Zeile nach Endprüfung geändert | **12 / 1 / 1** | Änderung → Änderung erkannt | Nach Prüfung mutiert, gestoppt | 11 · 4 · 1 · 7 | 0 · 0 · 0 · 0 | ausgelassen |
| Echoes · Schlusszeile nach Faktenprüfung neu | 24 / 0 / 0 | skript_note_unter_8 → skript_note_unter_8 | Neuer Schluss, 7,75 | 22 · 8 · 4 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Echoes · Notenschnitt 7,975 | **12 / 1 / 1** | skript_note_unter_8 → skript_note_unter_8 | Endtext unter 8 | 18 · 8 · 2 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Echoes · Faktenprüfung antwortet {} | **12 / 1 / 1** | ungültige Antwort → ungültige Antwort | Text ohne gültigen Faktenbefund | 20 · 8 · 4 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Try AI · zulässige Fassung | 8 / 1 / 1 | Annahme → angenommen | Endtext = gesprochen | 8 · 1 · 1 · 0 | 1 · 1 · 1 · 1 | simuliert gepostet |
| Try AI · nur Autorenmodell als Kritiker | 22 / 0 / 0 | skript_note_fehlt → skript_note_fehlt | Ohne unabhängige Note | 16 · 4 · 2 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Try AI · Zeile nach Endprüfung geändert | **8 / 1 / 1** | Änderung → Änderung erkannt | Nach Prüfung mutiert, gestoppt | 7 · 1 · 1 · 0 | 0 · 0 · 0 · 0 | ausgelassen |
| Try AI · Trick ohne klaren Vorteil | 24 / 0 / 0 | kein Sieger → kein Sieger | Nur A/B, kein Skript | 18 · 0 · 0 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Try AI · Note 7,99 | 18 / 0 / 0 | skript_note_unter_8 → skript_note_unter_8 | Endtext unter 8 | 14 · 2 · 2 · 0 | 0 · 0 · 0 · 0 | Fehler |
| Try AI · Aussage steht in keiner Antwort | **10 / 1 / 1** | fehlender Nachweis → unbelegt | Sprechertext unbelegt | 8 · 1 · 1 · 0 | 0 · 0 · 0 · 0 | ausgelassen |

Der Zähler „Text“ enthält Kritik und Fakten. Die vier letzten Zahlen stehen für Stimme, Rendern, Upload und Versand. Die beiden gültigen Fälle erreichten jeden dieser Schritte genau einmal mit Note 8. Ihre gesprochenen Zeilen lagen zuletzt in der Kritik und der Belegprüfung vor. Die gespeicherten Zeilen stimmten mit dem Stimmenargument überein. Alle zehn Negativfälle blieben vor diesen vier Schritten stehen. Die absichtliche Mutation bei Echoes erfolgt in der Bildregie, deshalb wurden dort sieben Bildattrappen aufgerufen.

Die grünen Fälle belegen die Freigabe funktionierender Entwürfe. Der Mehrbedarf an Textaufrufen bei leeren Faktenantworten ist sichtbar. Die alten zwölf Aufrufe führten zur unzulässigen Annahme, die 20 aktuellen umfassen die erneute Anforderung und den regulären Folgeversuch. Eine pauschale Kostensenkung ist daraus nicht ableitbar.

### Ton, Untertitel und Bilder

**Eigene Prüfung.** Wortzeiten wurden gegen die Stimmübergabe geprüft, unter anderem eine Verschiebung von 0,235 auf 1,235 Sekunden, fehlende oder falsche Wörter, rückwärts laufende Zeiten und nicht endliche Werte. Stumme Stimme und stummer Mix scheiterten getrennt mit simulierten PCM-Daten. Ein fehlendes oder abweichendes Titelbild im sichtbaren Cover sperrt. Geprüft wurden auch vertauschte Demo-Antworten, lange Prompts, doppelte Bildmuster, unpassende Bildzuordnung und ein veralteter Bauordner. Die Prüfung deckt keine beliebige Motivähnlichkeit ab.

Im Probelauf waren sieben Archivdateien nach der Größenabfrage offen. Die Messung schließt die Bilder jetzt direkt. Der Vergleich von Frame 0 arbeitet mit den Graustufenbytes. Zwei synthetische Muster ergaben bei identischen Kanten Abstand 0 und bei umgekehrten Kanten Abstand 4 von 4. Die Kontrolle des vorhandenen Bildrasters zeigt links die Überlagerung der Kopfzeile und den Satzüberlauf „WINDOW. HE HAD“, rechts jeweils die bereinigte Fassung. Das Raster ist eine Layoutprobe mit Platzhalterbildern.

![Vorher und nachher in zwei Layouts](qualitaet-2812-render.jpg)

**Frühere Medienmessung von Claude, hier nicht wiederholt.** Zehn lokale Videos vom 20. bis 26.12., 1080 × 1920, 60 fps, 27,6 bis 45,0 Sekunden, −14,0 bis −14,1 LUFS, kein gemeldeter schwarzer Abschnitt. Helligkeitsstreuung im ersten Bild 31 bis 43. Drei Videos wurden laut früherem Bericht im Raster betrachtet. Bei Echoes am 24.12. in den ersten zwei Sekunden und um Sekunde 21 fiel ein unbeteiligtes Porträt auf. Bei Try AI am 26.12. enthielt Bild 0 unbelegte Quellenverweise. Diese Messung gilt für frühere Videos.

Kein eigener Hörtest. Für echte Synchronität fehlen die zugehörigen Wortzeiten, `props.json` und `voice.mp3`. Die lokale Prüfung ersetzt weder die Sichtung des fertigen Videos noch einen Hörvergleich.

## Reproduktion im Worktree

Nur lesende Diagnose für genau diesen Zeitraum

```powershell
py -3.12 -B gf/diagnose_2812.py --bis 2026-12-28
```

Standardprüfung, neue Gruppen, vollständige Regression und Untertitelprobe

```powershell
py -3.12 -B tools/gf_offline.py
$neu = (Get-ChildItem tests/test_q28_*.py).BaseName -replace '^test_', ''
py -3.12 -B tools/gf_offline.py @neu
$gruppen = (Get-ChildItem tests/test_*.py).BaseName -replace '^test_', ''
py -3.12 -B tools/gf_offline.py @gruppen
node tools/untertitel_probe.mjs
git diff --check 403b37c..HEAD
git status --short --branch
```

Bei Einzelauswahl `s3_looks s3_render_props` gemeinsam in dieser Reihenfolge aufrufen. Der zweite Test braucht die lokalen Testdateien des ersten. Der Runner prüft vorab `offline_guard` und die Importpfade von `team`, `auto`, `gf`, `stimmen` und `tryai_tricks`. Fehlende Prüfkopien oder unbekannte Gruppennamen brechen ab. Der Runner findet vorhandene Pakete wie tzdata und Pillow ohne Installation. Ein Zwischenlauf mit verschwundener Prüfkopie wurde verworfen.

**Ausgangsmessung.** Zuerst scheiterten drei der vier Standardgruppen an der isolierten Umgebung. Nach Korrektur der Paketpfade umfasste der Bestand 30 Gruppen mit 177 Unittests und zwei Skripten mit 119 und 20 Einzelprüfungen. Vor Bereitstellung der lokalen S3-Dateien blieben fünf Fehler bzw. Fehlschläge und eine übersprungene Prüfung. Mit den Dateien waren in der S3-Gegenprobe 22 von 24 grün, eine blockiert, eine übersprungen.

**Endstand `2cde965`.** 44 von 45 Gruppen grün. Unter den 302 Unittests waren 300 erfolgreich, einer blockiert und einer übersprungen. Alle 125 neuen Testmethoden in 15 Gruppen bestanden. Zusätzlich meldeten die beiden Bestandsskripte 119 und 20 bestandene Einzelprüfungen. Auch die Node-Untertitelprobe bestand. Der vollständige Python-Befehl lieferte Exit 1. `s3_looks` scheitert wie am Ausgangsstand bei der Kompositionsprüfung an `PermissionError: offline: npx.cmd`. Die Lautheitsnormalisierung wurde mangels Referenzvideo übersprungen. Die Sperre blieb aktiv. Die früher separat berichtete Kompositionsprüfung aus der anderen Übergabe wurde hier nicht nachgestellt.

Die verwendete Prüfkopie stimmte byteweise mit 31 Python-Dateien aus `gf`, 45 Testdateien und acht Studio-Quelldateien überein. Nach der Korrektur der Bildzugriffe gab es im Abschlussprotokoll keine Ressourcen- oder Veraltungswarnungen mehr. `git diff --check` war sauber. Alle bestehenden Tests, Betriebsdaten und Workflows blieben unverändert.

### Unabhängige Prüfung und Grenzen

Die frühere Übergabe dokumentiert zwei Reviewrunden mit Korrekturen unter anderem an Versandstatus und Kritikerrollen. In der zusätzlichen unabhängigen Codex-Prüfung erhielt ein eigener Kontext nur Spec, Diff und bereinigte Ergebnisse. Er fand die erneute Prüfung eines bereits verworfenen Wortlauts, unbelegte Bildtexte und konkurrierende Markerschreibvorgänge. Sechs Teilfälle waren vor `99a8b31` rot. Beim Gegenlesen kam die ausgelassene Verneinung hinzu. Fünf weitere Teilfälle waren vor `55156a2` rot. Der Prüfer bestätigte die konkreten Korrekturen im Diff. Er führte die Tests nicht selbst aus. Die spätere Änderung für offene Bilddateien und den Diagnosehinweis wurde lokal getestet, ohne weitere unabhängige Abnahme.

## Nächste kontrollierte Abnahme

1. **Stand abgleichen.** Der lokale Git-Verlauf zeigt einen bereits anderweitig erstellten Merge `7ee1bec` mit `efcf080` als zweitem Elternstand. Die Folgeänderungen ab `411fade` fehlen in diesem Merge. Dieser Auftrag hat keinen Merge, Push oder Eingriff in den Betrieb ausgeführt. Ob extern etwas übernommen wurde, wurde nicht abgefragt.
2. **Erst nach separater Freigabe** je Kanal einen Entwurf ohne Veröffentlichung unter `GF_POSTEN=0` in einer isolierten Umgebung erzeugen. Das würde echtes Kontingent verbrauchen. Keine automatische Reservenutzung und kein Nachholen.
3. Pro Versuch Eingangs- und Endfassung, Kritikrollen und Autorenabgleich, Belegstellen, Zeitbedarf und Dienstaufrufe prüfen. Bei Echoes Einstieg gegen die konkrete Stelle lesen. Bei Try AI Eingabe, sichtbare Antworten und versprochenen Vorteil abgleichen. Bei widersprüchlichen Lernregeln die Rotation ausdrücklich klären, ohne Mindestnote oder Faktenpflicht zu senken.
4. Bild 0, Wechsel, Motiv, Textbeschnitt, Lesbarkeit und Wortzeiten gegen die Stimme im fertigen Clip prüfen. Ton, Aussprache und Synchronität anhören. Unklare ältere Versandzustände vor jedem möglichen erneuten Versand separat abgleichen. Eine Veröffentlichung bedarf eigener Freigabe.
