# LESSONS – geschaeftsfuehrer (TikTok-Automatik)

Format: **Fehler → Ursache → neue Regel → wo umgesetzt**. Neueste oben. Vor Code-Änderungen die neuesten 15 Einträge lesen.

## 31.12.2026 · Freie Modelltexte durch freigegebene ersetzt

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Das Faktentor ließ Vertauschungen, Übertreibungen und weggelassene Einschränkungen durch. | Code prüft nur Zahlen und Namen, den Rest trug ein Gratis-Modell. | Sprechtext und Caption je Karte fest freigeben und per Hash binden. | `themenkarten.freigabe_hash`, `tools/karte_freigeben.py` |
| RuntimeError wählte dreimal dieselbe Karte. | Nur harte Sperren wurden gemerkt. | Vor dem Bau als gescheitert vormerken, erst der Erfolg hebt es auf. | `themenkarten.beginnen` |
| Tempo in Wörtern je Minute täuschte bei Zahlen, Pausen blieben hörbar. | Falsches Maß, Pausen nur an Wortzeiten erkannt. | Zeichen je Sekunde ausgeschrieben, Pausen am Pegel. | `gf/ton.py` |

## 31.12.2026 · Themenkarten statt freier Themenwahl

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Probevideo verkaufte „Guanciale, Pecorino, genaue Mengen“ als neu, die normale Antwort nannte alles schon. | Kein Tor verglich Vorher und Nachher. | Was als neu verkauft wird, darf im Vorher nicht stehen. | `themenkarten.vergleich_ehrlich`, Test mit dem Originalfall |
| „Immer die gleichen Kategorien“. | Freie Themenwahl durch das Modell, Gedächtnis nur über Posts. | Kuratierte, belegte Karten. Kategorie rotiert auch über Entwürfe. Kein Rückfall auf das alte Format. | `gf/themenkarten.py`, `gf/tryai_karten.py` |
| Stimme 122 Wörter/Min, Musik wirkte übermächtig, obwohl rechnerisch rund 30 dB darunter. | Lange Pausen und langsames Tempo; die Mischung wurde nie gemessen. | Tempo und Abstand messen. Getrennte Spuren, Abstand in LUFS während der Sprache. Ein Zahlenwert ersetzt kein Hörurteil. | `gf/ton.py` |
| Eigener Fehler im Entwurf: eine an einem Tor gescheiterte Startkarte wäre bei jedem Termin erneut gewählt worden. | Auswahl kannte nur Posts. | Jede feste Reihenfolge braucht einen Ausweg nach Fehlschlag. | `themenkarten.gescheitert` |

## 31.12.2026 · Die Automatik sperrte sich selbst aus

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Kein Post mehr seit dem 17.12., Slots fielen an der Skript-Note aus. | Entscheidung „Note sperrt nicht“ (12.12.) war nur beim Video umgesetzt, Stimme und Tonabnahme hatten eigene Achten. | Eine Entscheidung steht an genau einer Stelle. | `gf/noten.py`, `tests/test_tore_3112.py` |
| Dieselben Hook-Typen und Domänen blieben dauerhaft gesperrt, Try AI fand kein Konzept mehr. | Rotation zählte die letzten n Posts ohne Zeitgrenze. Ohne neue Posts ändert sich das Fenster nie. | Jede Sperre, die aus früheren Erfolgen entsteht, verfällt mit der Zeit. Bei neuen Sperren fragen: Was löst sie, wenn nichts mehr erscheint? | `serie.gesperrte`, `FRIST_H` |
| Wochenlanger Ausfall ohne passenden Alarm. | Alarme maßen Quoten je Tag, nicht den letzten belegten Post. | Das Ergebnis selbst überwachen. | `gf.ausfall_pruefen` |

## 29.12.2026 · Freie Prüfungen vor knappen Modellaufrufen

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Sieben Echoes-Themen verbrauchten Modellaufrufe und scheiterten erst danach an Bildern oder Artikel. | Die kostenlose Prüfung lag hinter der bezahlten Kette aus Kritik, Recherche und Faktenblatt. | Was frei abfragbar ist, zuerst prüfen. | `team.vorpruefen`, `tests/test_q29_vorpruefung.py` |
| Eigener Fehler: erste Fassung war bei überlasteter Commons-Suche wirkungslos. | Attrappen kannten nur „geht“ und „geht nicht“. | Neue Abfragen einmal an echten Daten messen. Störung, negativer und positiver Befund getrennt behandeln. | `medien.AUSFAELLE` |
| Codex arbeitete nachts im selben Ordner weiter, sieben Commits fehlten im Merge. | Vor dem Merge nur den Arbeitsbaum geprüft, nicht das Reflog. | Vor Merge und Push Reflog und neue Commits des Zweigs ansehen. Eigene Kopie je Bearbeiter. | dieser Eintrag |

## 29.12.2026 · Gegenproben vor der Übergabe

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Ablehnung ließ sich über denselben Ersatzeinstieg umgehen. | Getrennte Prüfwege teilten sich kein Urteil. | Alle Fassungen eines Baus einschließlich Schluss und Ersatz nach dem exakten Wortlaut wiedererkennen. | `team._fakten_einmal`, `q28_review` |
| Aus „nicht 100% kostenlos“ wurde ein positives Versprechen. | Eine passende Zeichenfolge genügte. | Kurze Aussagen vollständig belegen und bei Verneinung den ganzen Satz zeigen. | `tryai_studio.pruefen`, `q28_review` |
| Zwei Schreiber konnten gegenseitig Termindaten überschreiben. | Nur das Ersetzen war atomar. | Die lokale Sperre umfasst auch das Lesen und den Zustandsabgleich. Konkurrenz und Abbruch getrennt prüfen. | `gf._posted_setzen`, `q28_termine`, `q28_review` |
| Die simulierte Versandannahme deckte den vorhandenen Status `publishing` zunächst nicht ab. | Zu enger Antwortvertrag. | Annahme mit ID und öffentliche Bestätigung getrennt prüfen. | `2cf982f`, `q28_termine` |
| Sieben offene Archivbilder im Durchgang. | Für die Größe geöffnete Dateien blieben bis zur Speicherbereinigung offen. | Bild unmittelbar im Kontextmanager schließen, Warnungen im Durchlauf kontrollieren. | `remotion_echoes._masse`, `q28_archiv` |
| Eine verschwundene Prüfkopie machte einen Zwischenlauf unbrauchbar. | Der Runner prüfte seine Isolation nur beim Start. | Vor jedem Folgeprozess auf vorhandene Sperrdatei und Testordner prüfen. Bei Übernahme zuerst HEAD, Status und laufende Prüfläufe abgleichen. | `tools/gf_offline.py`, [Übergabe](docs/uebergabe-2812.md) |

## 28.12.2026 · Widersprüchliche Regeln und stille Freigaben

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Echoes erreichte die Skriptnote 8 kaum, Einstiege wie „Never let dogs jump Overtoun Bridge!“. | Rotation, gelernte Regeln, Tagesplan und Kritiker gaben sich widersprechende Vorgaben. Bei Gleichstand entschied die Listenposition. | Eine harte Vorgabe allen Rollen gleich nennen. Bei jeder neuen Sperre prüfen, wer noch das Gegenteil verlangt. | `team.einstiegsrahmen`, `serie.hook_anweisung(gesperrt=…)`, `team.NACHRANGIG`, `team.einstieg_planen` |
| `{}` der Faktenprüfung galt als bestanden, `facts` statt `fakten` als leeres Faktenblatt. | `.get(feld, [])` macht aus einer fehlenden Antwort ein Ergebnis. | Fehlendes Pflichtfeld ist kein Urteil. Nächste Route fragen, danach sperren. | `team.ruf`, `team.faktenpruefer`, `tests/test_q28_echoes.py` |
| 7,975 wurde als 8,0 freigegeben. | Rundung vor dem Grenzvergleich. | Grenzen immer mit dem ungerundeten Wert vergleichen. | `team.kritiker_runde`, `tests/test_q28_noten.py` |
| Text nach Note und Beleg geändert, trotzdem gesprochen. | Prüfungen hingen am Ablauf, nicht an der Fassung. | Freigabe an den genauen Wortlaut binden und direkt vor der Stimme vergleichen. | `team._bauen`, `tryai_tricks.bauen`, `tests/test_q28_durchgang.py` |
| Porträt eines Unbeteiligten über der Tatfrage, Videonote 9. | Jedes zeitlich passende Artikelbild durfte Titelbild werden. | Porträts nur bei Namensnennung, Ereignisbilder zuerst. Videos ansehen, Noten reichen nicht. | `team.fremde_person`, `tests/test_q28_bild_thema.py` |
| Try AI zitierte erfundene Umfragen und Reports. | Der Einstiegstyp „beleg“ wurde ohne Quellenmaterial vergeben. | Einen Typ nur vorgeben, wenn die Abteilung das Material dafür hat. | `team.NACHRANGIG` |
| Eigener Fehler: `s3_render_props` rot nach neuer Testaufteilung. | Der Test nutzt Musikdateien, die `s3_looks` im selben Ordner erzeugt. | `s3_looks` und `s3_render_props` immer zusammen und in dieser Reihenfolge starten. | `docs/QUALITAET-2812.md` |

**Bewährt:** `gf/team_fehler.json` liegt in jedem Zustands-Commit. `git show <commit>:gf/team_fehler.json` zeigt die echten Rollenantworten. Das klärte in Minuten, was die Fehlermeldungen offenließen.

## 23.12.2026 · Modellwechsel

Lauf 51390091046 scheiterte trotz erreichbarem Flash Lite. Der Starttest und die Produktionskette verwendeten verschiedene Modelllisten. Eine bestätigte Alternative beim Ausfall des ersten Modells ausprobieren und ihren Alias für die Videokritik sperren. In freellm_start.py, auto.py und kritiker_video.py umgesetzt. test_produktionsausfall.py prüft auch fehlende Bestätigung und aktive Sperre.

## 14.12.2026 · TikTok-Slots nachmessen

| Fehler | Ursache | Neue Regel | Umsetzung |
|---|---|---|---|
| Try AI 10:37, 4,6 s ohne Wechsel | Die S3-Schlusskarte überdeckte den bereits geteilten CTA-Abschnitt. | Szene und sichtbare Ebenen zusammen prüfen. Am Ende des tatsächlichen MP4 erneut messen. | `studio/src/Look.tsx` |
| Try AI 13:37, 51,6 s | Die reale Sprachzeit stand erst nach TTS fest. Eine Fassung des Vormittags enthielt zweimal denselben Keyword-CTA. | Doppelte Aufforderung vor TTS entfernen. Moderate Überlänge einmal mit Audio und synchronen Wortzeiten straffen. | `gf/tryai_tricks.py` |
| Echoes 12:07, nur zwei echte Bilder nach bestandenem Vorcheck | Der Vorcheck zählte eine neue Suche nur nach Zeit und URL. Die Bildregie verwarf viele Treffer erneut und der Schnitt prüfte die Sichtbarkeit bisher nicht. | Vorprüfung und Bildregie verwenden denselben Pool. Lizenz, Inhalt, Datum, Dateidubletten und Sichtbarkeit zählen im jeweiligen Schritt. | `gf/medien.py`, `gf/team.py`, `gf/remotion_echoes.py` |
| Gemini-TTS wiederholte im 13:37-Slot dieselbe 429-Antwort | HTTP-Ablehnung und vorübergehende Fehler teilten die bisherige Vierer-Schleife. | 4xx sofort zum verfügbaren Ersatz führen. Bei Transportfehlern die verbleibende Zeit begrenzen und Text/TTS separat messen. | `gf/stimmen.py`, `tests/test_tiktok_mediensperren.py` |

## 13.12.2026 – S3 Looks (Claude Opus 5.5, Branch `s3-looks`)

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 37 | Erste Echoes-Cover: Hook in Schreibmaschinenschrift direkt über unruhigem Archivbild kaum lesbar; Zahl-Cover zeigte „6“ (Tag) statt „2,000“. | Layout am leeren Hintergrund gedacht, nicht am echten Bild; „erste Zahl“ statt „wichtigste Zahl“. | Cover immer mit echtem Bild als Standbild in Handygröße (390 px) prüfen; Text über Fotos nur auf fester Fläche; größte Ziffernfolge wählen. | `Look.tsx Cover`, `_tmp/kontakt_cover_390.png` |
| 38 | Erste Echoes-Looks unterschieden sich nur am Rand, die Szenen blieben braun/rot. | Szenenfarben waren in `Echoes2.tsx` fest verdrahtet. | Look = Palette bis in jede Szene; Kontaktbogen aller Looks nebeneinander, bevor ein Look als „eigen“ gilt. | `Echoes2.tsx LOOK_FARBEN` (MITTEL/TIEF/KARTE_BG/LAND) |
| 40 | Eigener Fehler: neue Ehrlichkeitsregel sperrte zuerst wahre Zeilen (Apostroph als Zitat, „in 30 Sekunden“), die Nachbesserung erneut („Es gibt 100 Prozent…“, loses „nur“). | Regeln gegen den Fehlerfall geschrieben, nicht gegen typische wahre Sprechertexte; Auslöserwörter zu häufig. | Jede neue Sperrregel braucht neben dem Fehlerfall mehrere wahre Gegenbeispiele im Test; Auslöser nur aus eindeutigen Wörtern; Nachbesserung wieder unabhängig prüfen lassen. | `looks.skript_ehrlich`, `tests/test_s3_looks.py` |
| 39 | Erzeugte Musik (23 MB) hätte das öffentliche Repo aufgebläht. | Binärdateien wie Code behandelt. | Selbst erzeugte Medien deterministisch (Seed) und nur das Rezept versionieren; Bytegleichheit nach Neuerzeugung prüfen. | `musik_pool.py`, `looks.musik_sicherstellen`, `.gitignore` |

## 13.12.2026 – S2-Rest (Claude Opus 5.5, Branch `s2-rest`)

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 28 | Titel-Trick: „Eel River (California): … 14-foot eel with a human face“ bestand Themenbezug und Faktenblatt. | Geprüft wurde nur, ob der Artikel zum Namen passt und ≥ 3 Fakten liefert, nicht ob die Kernaussage in der Quelle steht. | Kernaussage (nach dem Doppelpunkt) braucht eine Belegstelle vor dem Autor: Code-Fenster mit allen Zahlen + Kernwörtern, sonst wörtliches Zitat vom Prüfmodell, das Code im Quelltext wiederfindet. Live-Probe 15 Themen: Aal abgelehnt, auch „600 Hunde“ (Overtoun) und „80 Mio. Bäume“ (nicht im genutzten Text). | `gf/beleg.py`, `team.recherche()`, `tests/test_s2_hookbeleg.py` |
| 29 | LLM-Aufruf lief 492 s bei 420 s Budget; HTTP 413 wurde 7× identisch wiederholt. | Timeout fest 75 s ohne Restzeit; jeder Fehler gleich behandelt. | Timeout = Restzeit, Timeout/429 → Modell überspringen, 413 → einmal gekürzt (Faktenblatt bleibt), sonst Abbruch mit Ursache. | `gf/auto.py llm()`, `tests/test_s2_llm_budget.py` |
| 30 | Lokal hingen `auto`/`auto:smart` je 75 s, `gpt-oss-120b` antwortete in 0,3 s. | Router-Verhalten von FreeLLMAPI (lokal), nicht im Code sichtbar. | Vor Läufen alle Kettenmodelle einzeln messen; ausdrückliches Modell als letzter FreeLLM-Versuch. Router-Einstellung bleibt Nicos Entscheidung. | `auto.RUECKFALL_MODELL` |
| 31 | Lernschleife ordnete 0 von 32 eigenen Posts zu. | Analytics liefern die Post-ID als `latePostId`, verglichen wurde `_id` (Analytics-ID). | API-Felder an der Doku prüfen (Zernio docs_search), Zuordnungsquote in `gewinner.json` mitschreiben. | `lernen.py`, `tests/test_s2_serie.py` |
| 32 | Feste Beispiel-Hooks im Prompt wurden wörtlich kopiert („Hör auf, ChatGPT so zu fragen“ 3×). | Prompt-Beispiele wirken als Vorlage. | Keine festen Beispiel-Hooks; Hook-Typ aus der Rotation mit Strukturvorlage, Mechanismus per Code geprüft. | `gf/serie.py`, `tryai_tricks._hook_regel`, `team.hook_erzwingen` |
| 36 | Codex (49dcf18): „The report rejects the story that 113 victims had their throats torn out“ belegte genau diese Behauptung; ein erfundener vierter Fakt (Rubinkette) kam ins Autorenbriefing, weil drei andere belegt waren. | Wortüberschneidung ohne Polarität; die Schwelle „≥ 3 belegt“ wurde als Freigabe für alle Fakten gelesen. | Dementi/Zweifel im Belegfenster → Code entscheidet nie positiv, Prüfmodell urteilt, seine Zitate dürfen nicht aus einem Dementi-Satz stammen. Ins Briefing nur Aussagen mit Belegstelle (Fakten und „offen“). | `gf/beleg.py` `DEMENTI`/`polaritaet_passt`, `team.recherche`, `tests/test_s2_hookbeleg.py` |
| 34 | Eigener Fehler: Live-Belegprobe und Entwürfe liefen lokal während eines Produktions-Slots; der Cloud-Lauf 13:37 bekam schon beim ersten Aufruf `gpt-oss-120b` 429 und scheiterte. | Lokale Desktop-App und Cloud-Container nutzen vermutlich dieselben Gratis-Provider-Schlüssel; Kontingente wurden nicht als geteilt behandelt. | LLM-lastige lokale Läufe (Proben, Entwürfe) nur außerhalb der Slot-Fenster, sequentiell, Gemini-TTS im Entwurf aus. Vorher Slot-Plan prüfen. | `_tmp/runner/entwurf_lauf.py`, `CLAUDE-S2.md` Entscheidungen |
| 35 | Entwurf Try AI: Richter und Bildmodell (9/10) ließen eine Schein-Demo durch (86 vs. 68 Zeichen, Vorher englisch/Nachher deutsch, Skript beschreibt Antworten falsch). | Nur LLM-Urteile, keine messbare Mindestanforderung an die Demo. | Messbares zuerst per Code: Länge, Ähnlichkeit, gleiche Sprache (`demo_sichtbar`); unabhängige `video-qc` vor jeder Freigabe. | `tryai_tricks.demo_sichtbar`, `tests/test_s2_serie.py` |
| 33 | Eigener Fehler: neue Mechanismus-Sperre am Upload-Tor ließ einen S1-Test scheitern (Test-Hooks „Hook v1…v6“ = Typ „zahl“). | Neue Sperre auf Altbestand ohne S2-Felder angewendet. | Neue Sperren nur auf Daten anwenden, die das neue Feld tragen; S1-Regression nach jeder Tor-Änderung. | `gf.serie_sperre()` |

## 12.12.2026 – S2-Bildvorcheck

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 24 | Echoes akzeptierte im dritten Versuch eine schon verwendete Quelle. | Die Duplikatprüfung galt nur für die ersten beiden Versuche. | Auch der letzte Versuch muss alle Eingangssperren bestehen. Nach drei Duplikaten den Slot vor dem Skript auslassen. | `gf/team.py` und `tests/test_s2_quellensperre.py` |
| 27 | Echoes-Backlog voller erfundener Einzeiler ohne Namen („A worker found a boneless hand…“), 7 von 9 ohne Quelle, Slots fielen aus. | Der Planer-Prompt fragte nur nach Scroll-Stoppern. Die gelernte Regel „Avoid starting with … proper nouns“ galt dem gesprochenen Hook, wurde aber auf die Themenzeile angewendet. | Nico 13.12.: Echoes plant nur dokumentierte Ereignisse als „Wikipedia-Artikeltitel: Hook“. Der Titel dient nur der Recherche, die Hook-Regeln gelten danach. Themen ohne Namen werden verworfen, alte übersprungen. | `gf/gehirn.py` `artikel_format()`/`naechstes_thema()`, `tests/test_s2_themenformat.py` |
| 26 | Trockenlauf 12.12.: Thema „14-Fuß-Aal mit Menschengesicht“ bekam den Artikel „Eel River (California)“ und bestand Quellen- und Bildvorcheck (20/20). | `_passt` zählte Teilwörter im ganzen Artikel („eel“ aus dem Flussnamen, „head“ in „headwaters“), der Bildvorcheck prüft nur Jahre. | Der Artikelname zählt nicht als Beleg. Entweder steht der Artikelname im Thema, oder die ersten 700 Zeichen enthalten mind. 2 ganze Themenwörter. Lieber ein echtes Thema verwerfen als falsche Belege zeigen. | `gf/team.py` `_leitbezug()` und `tests/test_s2_themenbezug.py` |
| 25 | Die isolierte S1-Prüfung scheiterte zuletzt an fehlenden Render-Props. | `gf/out` verweist im S2-Worktree auf den Hauptcheckout. Nur die MP4s wurden kopiert, der Test liest für das Spanisch-Video auch `props.json`. | Gemeinsame Ausgabepfade vor Tests prüfen. Im isolierten Testbaum die vorhandenen MP4s und benötigten Begleitdateien gemeinsam vorab prüfen. | Isolierter Testbaum unter `_tmp/`, weiterer S1-Lauf in `QUESTIONS.md` festgehalten |

## 12.12.2026 – Session S1c (Abschluss vor Merge, Claude Opus 5.5)

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 9 | Try AI brach erneut mit `'list' object has no attribute 'get'` ab (Ehrlichkeits-Pruefer) – nach #7 | #7 nur an einer Aufrufstelle geflickt; `gehirn._json` liefert ohne passenden Schluessel das groesste JSON, auch eine Liste | Fehlerklasse an der Quelle beheben, nicht am Symptom: `team.ruf` normalisiert JEDE Rollen-Antwort auf ein Objekt (Liste -> passendes Objekt, sonst neuer Versuch) | `team._als_objekt()` + Test „JSON-Liste statt Objekt“ |
| 10 | Echoes-Slot verloren: „keine belastbare Quelle“ (Man from Taured = nur Wikipedia-Weiterleitung) | `recherche()` wirft, `_bauen` fing das nicht ab | Fehlende Quelle = anderes Thema (max. 3), erst dann sichtbarer Fehler | `team.recherche_mit_ersatz()` + Test |
| 11 | Offline-Tests lagen nur in `_tmp/` (gitignored), Tests 6 + Stimme liefen nach Review-2-Fixes rot, ohne dass es jemand merkte | Tests nicht versioniert, nach Code-Aenderung nicht erneut gelaufen | Tests gehoeren ins Repo (`tests/`), nach jedem Fix-Commit komplett laufen lassen | `tests/test_s1_offline.py` |
| 12 | Eigener Fehler: Testlauf schrieb `gf/archiv/x` ins echte Repo | Test rief `produziere` ohne umgelenktes `ARCHIV` | Jede neue Schreibstelle im Test sofort auf TMP umlenken; nach Testlauf `git status` pruefen | Test setzt `kritiker_check.ARCHIV = TMP/...` |
| 13 | Trockenlauf „haengt“ 28 Min. ohne Ausgabe | FreeLLMAPI-App lief nicht; Rueckfall Pollinations mit 7 Versuchen + wachsenden Pausen (~20 Min./Aufruf); stdout gepuffert | Vor jedem Lauf Dienst pruefen (einmal starten, 30 s, sonst klarer Abbruch); Gesamt-Zeitbudget je LLM-Aufruf; Log ungepuffert | `auto.freellm_bereit()`, `auto.LLM_BUDGET_S`, `gf.py __main__`, Windows-Aufgabe „FreeLLMAPI Autostart“ |
| 14 | Kalibrierung brauchte yt-dlp/Download von TikTok, in der Cloud nie lauffaehig | Kritiker brauchte die Videodatei | Frame 0 + Raster + Messwerte beim Bauen archivieren (`gf/archiv/`), Kalibrierung nur daraus | `kritiker_check.archivieren()`, `kalibrieren.archiv_eintrag()` |
| 15 | Harte Sperre „Hook-Text in Frame 0“ bestand, obwohl Frame 0 keinen Hook zeigte (TryStudio blendete den Titel ein, Echoes ueberstrahlte ihn mit einem Blitz) | Pruefung las nur props, nicht das gerenderte Bild; Vorlagen animierten auch Szene 1 ab Bild 0 | Frame 0 nach jeder Vorlagen-Aenderung als Bild ansehen; erste Szene steht ab Bild 0 fertig da | `TryStudio.tsx` (start0), `Echoes2.tsx` (Eingang/Uebergang bei s=0) |
| 16 | Try AI „erster Wechsel 25,8 s“, Einstellungen 10-13 s | Messung (Schwelle 0,12 je Bild) uebersah weiche Uebergaenge hell auf hell; Vorlage hatte eine Szene pro Satz | Messung an Soll-Szenen aus props eichen; Schwelle NICHT senken (Fehltreffer x3), sondern Wechsel sichtbar machen (Farbwisch, Spotlight-Punch-in) und lange Szenen teilen | `kritiker_check.messen`, `tryai_studio.teilen`, TSX |
| 17 | Echoes ~2 Min. je Bild | NVIDIA antwortete 410 (Gone), nur 403/404 galten als tot -> 5 Versuche + 120 s Pausen je Bild | Tote Quelle = 401/402/403/404/410, sofort fuer den Lauf aus; Vorabpruefung; <= 20 s je Bild; Echoes ohne KI-Bilder | `bilder.py`, `nischen.json ki_bilder` |
| 18 | CTA „Comment GEL and I'll send the lab reports“ (gibt es nicht) | Eigener Fehler: mein Prompt-Beispiel („…and I'll send part 2“) legte ein Versprechen nahe | Prompt-Beispiele nie mit Versprechen; per Code pruefen (Versand-Woerter) | `kritiker_check.cta_verspricht`, `team.cta_erzwingen` |
| 19 | Echoes-Video aus allgemeinem Ortsartikel gebaut („0 Fakten“) | Faktenblatt-Laenge wurde nicht geprueft | < 3 Fakten = keine belastbare Quelle -> Ersatzthema | `team.recherche` |
| 20 | Eigener Fehler: Trockenlauf brach mit NameError ab (`cfg` in `remotion_echoes.pruefen`) | Test pruefte nur die Hilfsfunktion `stempel_fuer`, nicht die Aufrufstelle | Neue Parameter immer an der echten Aufrufstelle testen; AST-Pruefung „Name ohne Parameter“ | Test `pruefen: deutscher Stempel…` |
| 21 | Eigener Fehler: alter Echoes-Lauf lief 50 Min. parallel weiter | `Stop-Process` traf den `py`-Starter, der Python-Kindprozess lief weiter | Nach dem Beenden mit `Get-CimInstance … CommandLine` pruefen, ob noch `python.exe gf/gf.py` laeuft | dieser Eintrag |
| 22 | Eigener Fehler: Commit trotz rotem Test (`grep -E "FAIL|^ALLE" && git commit`) | `grep` war auch bei FAIL erfolgreich -> Commit lief | Nur committen, wenn „ALLE … BESTANDEN“ im Log steht UND kein FAIL (`if grep -q … && ! grep -q FAIL`) | Ablauf dieser Session ab Commit 101532e |
| 23 | Rueckfall „Themenfoto ohne Wortbezug“ fuellte Echoes mit Ortsfotos von 1890/1906 zu einem Ereignis von 1994 | Mehr Bilder um jeden Preis statt passender Bilder | Lieber Slot auslassen als vorgetaeuschte Belege; Bilder ohne Bezug nie als Archivbeleg | zurueckgenommen (Commit „Rueckfall … zurueckgenommen“), Sperre mind. 6 echte Bilder |

## 12.12.2026 – Session S1 (Abschluss, Claude Opus 5.5)

| # | Fehler | Ursache | Neue Regel | Wo umgesetzt |
|---|---|---|---|---|
| 1 | Übergabe meldete S1-Punkte als „erfüllt“, obwohl nur die Syntax geprüft war. Davon falsch: Anker „Most videos deserve 5-6“ noch drin; `stimmen.stimme(skript_note=…)` aufgerufen, Parameter fehlte (jeder Try-AI-Lauf wäre abgestürzt); `autor_modell` nie übergeben (Prüfung wirkungslos); Duplikat-Kennzeichen erst NACH dem Upload; Lock in `anstoss.ps1` fehlte; Fehler-Slot ohne Exit ≠ 0 | „Syntax OK“ als Beleg gewertet, kein Lauf | Status nur „getestet“ mit gezeigter Ausgabe; sonst „geschrieben-ungetestet“ oder „blockiert“. Jeder Punkt mit Datei:Zeile | `_HANDOVER.md`-Format, `_tmp/test_s1_offline.py` (24 Prüfungen) |
| 2 | Kaputte Zeichen in `tryai_tricks._kurz` (`•` → `â€¢`, `…` → `â€¦`): Aufzählungszeichen wurden nicht mehr entfernt, Kürzung endete mit Zeichensalat im Prompt | vermutlich: Datei in der Vorsession mit falscher Kodierung (cp1252) gelesen und als UTF-8 geschrieben (nicht mehr nachweisbar) | Python-Dateien nur mit `encoding="utf-8"` lesen/schreiben; vor Commit `git diff` auf `Ã`/`â€` prüfen | Fix + Test in `_tmp/test_s1_offline.py` |
| 3 | Übergabe behauptete, Trockenlauf und Duplikat-Test seien blockiert (FreeLLM/Secrets fehlen) – beides war vorhanden | Voraussetzungen nicht geprüft | Vor „blockiert“: Dienst anpingen (`curl` auf Port) und Keys nur auf **Vorhandensein** prüfen (nie Wert ausgeben) | dieser Eintrag |
| 4 | Eigener Fehler: Trockenlauf mit ungültigem Zernio-Key (Schutz gegen Posten) → `lernen.py` schrieb `zahlen.json` mit 0 Videos | `lernen.holen()` brach bei HTTP ≠ 200 still ab und lieferte `[]`; `main()` überschrieb damit die echten Zahlen (gleiches Risiko in der Cloud bei abgelaufenem Key) | API-Fehler nie als „keine Daten“ speichern: Ausnahme werfen, Datei bleibt. Trockenläufe nur auf committetem Stand, danach Zustandsdateien per `git checkout` zurück | `lernen.py:holen()` wirft jetzt `RuntimeError`; Dateien aus git wiederhergestellt |
| 5 | Sperre nur in einem von drei Bauwegen als echte Umbau-Schleife (Echoes ohne Kritik an den Autor, Try AI nur 2 Runden) | Schleife dreimal von Hand kopiert | Gemeinsame Logik einmal als Funktion, alle Wege nutzen sie | `kritiker_video.umbau_schleife()` + `sperre_pruefen()` |
| 6 | Tageslimit ElevenLabs schrumpfte im Tagesverlauf | Formel nahm den schon um den Tagesverbrauch verringerten Rest | Tageslimit = (Rest zu Tagesbeginn − Reserve) / Tage bis Reset | `elevenlabs.tagesbudget()` + Test |
| 7 | Trockenlauf Try AI brach ab: Skript-Kritiker lieferte `[ {...} ]`, `r.get` → AttributeError (Slot verloren) | `gehirn._json` gibt je nach Modell Liste oder Objekt zurück; nur TypeError/ValueError abgefangen | Jede LLM-JSON-Antwort vor `.get` auf dict normalisieren | `tryai_tricks._skript_note()` + Mini-Test |
| 8 | Kalibrierung 12.12.: Video-Kritiker (gemini-flash-lite) gibt Top und Flop dieselbe Note (Echoes 4,0/4,0, Try AI 4,2/4,2) | Kritiker sieht nur ein Standbild-Raster; Unterschiede in Views kommen aus Hook/Ton/Thema | Note-Sperre erst scharf schalten, wenn die Kalibrierung trennt; sonst sperrt sie zufällig | offener Punkt an Nico (Bericht) |

## 14.12.2026 · Echoes-Hook und Faktenblatt

| Fehler | Ursache | Neue Regel | Umgesetzt in |
|---|---|---|---|
| Passender Artikel wurde nach einer überzogenen Kernaussage sofort verworfen. Im zweiten Live-Test änderte der Prüfer den Wortlaut seines Zitats beim Abschreiben. | Themenwahl, Hook und Artikel wurden gemeinsam verworfen. Der Prüfer erzeugte erneut freien Text aus dem Artikel. | Ein Korrekturversuch auf wörtlichen Quellenfenstern. Prüfer und Faktenblatt wählen vorhandene Passagen per Nummer, der bestehende Nachweis prüft Quelle, Wortlaut und Zahlen erneut. | `gf/team.py`, `gf/beleg.py`, `tests/test_echoes_hook_reparatur.py` |
| Zwei mehrzeilige Prompt-Edits scheiterten schon beim Python-Import. | Die äußere Skriptvorlage wandelte die beabsichtigten Zeilenumbruch-Escapes vor dem Schreiben in echte Zeilenumbrüche um. | Bei generierten Python-Edits den geschriebenen Text vor der Testsuite mit `compile` prüfen und Escapes erst auf der inneren Ebene einsetzen. | Syntaxprüfung und gezielter Testlauf vor der finalen Regression. |
| Try AI: Antwort B verlangte fehlenden Eingangstext, obwohl A die Aufgabe ausführte. | Der Ideen-Chef schrieb Grundaufgabe und Trick-Prompt getrennt. | Für einen A/B-Test dieselbe vollständige Grundaufgabe technisch wiederverwenden. Der zweite Aufruf erhält nur den Trick zusätzlich. Die Richterprüfung bleibt aktiv. | `gf/tryai_tricks.py`, `tests/test_tryai_gleiche_eingabe.py` |

- 19.12.2026 (Claude): docs/dispatch.diff als Notiz geloescht, test_alarm liest sie -> Test rot. Ursache: Datei nicht vor dem Loeschen per grep auf Verwendung geprueft. Regel: vor dem Loeschen untracked Dateien immer `rg <dateiname>` laufen lassen. Umgesetzt: Datei versioniert.
- 31.12.2026 (Claude): Termin 10:37 ohne Post. Ursache: Probevideos am selben Tag hatten das Tagesbudget der Stimme verbraucht, und das Zeichenlimit markierte die Themenkarten zusaetzlich als gescheitert. Regel: vor Probelaeufen den Rest fuer die naechsten Termine pruefen; ein Limit ist kein Fehler der Karte. Umgesetzt: `elevenlabs.SPIELRAUM`, `themenkarten.zuruecknehmen()`. Beleg: Lauf 52965871991, Post 13:42 online.
