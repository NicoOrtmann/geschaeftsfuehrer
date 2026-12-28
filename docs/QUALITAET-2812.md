# Auto-Shorts · Qualität und Ausfälle · Stand 28.12.2026

Nur lokal in `C:/Code/GF-Qualitaet-2812`, Zweig `codex/gf-qualitaet-2812`, ab `403b37c`. Kein Push, kein Merge, kein echter Modell-, Stimmen- oder Plattformaufruf. Der laufende Betrieb hat noch den Altstand.

## Das Wichtigste

1. **Null belegte Veröffentlichungen an 56 geplanten Terminen (22. bis 28.12.).** 55 Termine sind protokolliert, 18 erreichten ein fertiges Video, 38 endeten gesperrt, 14 mit Fehler, 3 als Test, 1 offen.
2. **Echoes blockierte sich mit widersprüchlichen Regeln selbst.** Die Rotation verlangte Einstiege, die die gelernten Regeln verbieten. Die Kritiker straften sie ab, danach fehlte die Note 8 für die Stimme.
3. **Fünf unzulässige Fassungen kamen am Altstand bis zum simulierten Versand**, darunter eine Faktenprüfung, die nur `{}` antwortete. Am neuen Stand werden alle fünf vor der bezahlten Stimme gestoppt, je Kanal läuft ein zulässiger Fall durch.

Ob echte Modelle jetzt häufiger die 8 erreichen, ist offline nicht messbar.

## Warum die Produktion scheitert

Zählung: `py -3.12 -B gf/diagnose_2812.py` (nur lesend, sieben Kalendertage, Termine in UTC). Ein Termin kann mehrere Gründe haben.

| Ursache | Termine | Beleg |
|---|---:|---|
| Skriptnote unter 8 | 18 | 14 davon standen bisher unter dem Sammelgrund „Stimmprofil oder Tonabnahme“. Alle 14 tragen `edge` und `skript_note_unter_8`. |
| Textmodell nicht erreichbar | 14 | 21 Ereignisse, davon 11 am 23.12. und 1 am 28.12. Fast immer Zeitüberschreitung, oft mit HTTP 429. |
| Zu wenige Archivbilder | 9 | Die Themenplanung kannte den Bildbedarf nicht. |

**28.12. bis 17:08 UTC:** 1 Plan, 7 Termine, 12 Versuche, 9 Fehler, 3 Videoereignisse ohne Datei. Sechs Fehler nennen Noten von 3,0 bis 5,5, einer `None`, einer keinen klaren Sieger, einer das 420-Sekunden-Budget. Danach scheiterte auch der Termin 18:37 UTC mit 5,0 und 4,0 (Hauptkopie, `be0189b`, nicht in der Tabelle).

### Ursachenkette bei Echoes

Quelle sind die echten Rollenantworten in `gf/team_fehler.json` aus den Zustands-Commits (49 Läufe, 959 Antworten).

1. Seit dem 17.12. erschien nichts, deshalb blieb die Rotation stehen. Gesperrt waren `ergebnis`, `pov`, `zahl`.
2. Bei Gleichstand entschied die Listenposition. In 15 von 15 gescheiterten Skriptläufen bekam der Autor `liste`, `warnung`, `frage`.
3. Die gelernten Regeln verlangen das Gegenteil: Opferzahl zuerst, Fragen verboten. Am 28.12. verlangte das auch der Tagesplan.
4. Der Chefredakteur schrieb meist einen Zahlen- oder Ergebniseinstieg. Die Rotation ersetzte ihn durch einen Befehl.

| Lauf 28.12. (UTC) | Chefredakteur | Nach der Rotation | Ende |
|---|---|---|---|
| 09:03 Overtoun Bridge | „300 dogs jumped from this stone bridge.“ | „Never let dogs jump Overtoun Bridge!“ | Einstieg ohne Beleg |
| 11:25 Johnstown | „2,208 people died when this gutted dam broke.“ | „How did a dam release 14.55 million cubic meters?“ | Kritiker 3 und 4, zwei weitere waren das Autorenmodell. Note 3,5 („forbidden direct question“) |
| 14:26 Waratah | „211 souls vanished on the night of July 1909.“ | „Never board a ship lacking a wireless telegraph.“, dann „Why did 92 passengers …“ | Faktenprüfung |

**Waratah genauer:** Die erste Faktenprüfung antwortete `{}` und galt als bestanden. Die spätere beanstandete Zeile 4, nicht den neuen Einstieg. Die Meldung „Neuer Einstieg scheitert“ war also falsch.

Die niedrigen Noten sind echte Urteile, kein Rechenfehler: Für die Läufe um 09:51, 11:25 und 15:59 UTC liegen die Kritikerantworten vor und passen zur gemeldeten Note. Den Lauf um 08:40 hat der zweite Versuch überschrieben.

### Try AI

- Der Kritiker sah nur den Sprechertext und zog Punkte für fehlende Overlays und Schnitte ab.
- 6 von 34 Einstiegen seit dem 18.12. nannten erfundene Quellen, etwa „Der offizielle OpenAI-Report zeigt es schwarz auf weiß.“ Die Rotation vergab dafür den Typ `beleg`, obwohl es kein Quellenmaterial gibt.
- `None` am 28.12. entstand, weil zweimal dasselbe Modell wie der Autor als Kritiker antwortete.
- Warum am 28.12. um 12:40 UTC kein Experiment gewann, ist nicht mehr feststellbar. Der zweite Versuch hat das Protokoll überschrieben.

## Was repariert wurde

@@TABELLE_REPARATUR@@

## Durchgängige Gegenproben

`tests/test_q28_durchgang.py` läuft durch `gf.produziere` bis zur Versandgrenze. Ausgetauscht sind Textmodell, Stimme, Bilddownload, Remotion-Prozess, Bildmodell und Plattform. Alle Eingaben sind erfunden.

@@TABELLE_DURCHGANG@@

## Lokale Videos

**Gemessen:** zehn Videos vom 20. bis 26.12., alle 1080×1920 bei 60 fps, 27,6 bis 45,0 s, −14,0 bis −14,1 LUFS, kein schwarzer Abschnitt, Helligkeitsstreuung im ersten Bild 31 bis 43. **Angesehen** (Bildraster, kein Ton): drei Videos.

| Video | Gesehen | Folge |
|---|---|---|
| Echoes 24.12., Bild 0 bis 2 s und bei etwa 21 s | Porträt eines Unbeteiligten über der Tatfrage, Videonote trotzdem 9 | Porträt nur bei Nennung, Ereignisbilder zuerst |
| Echoes 24.12., mehrere Stellen | Kopfzeile liegt über der Bildüberschrift | Kopfzeile blendet aus |
| Beide Kanäle | Untertitel wie „WINDOW. HE HAD“ | Gruppen enden am Satzende, Markierung folgt sofort |
| Try AI 26.12., Bild 0 | „Laut einer Umfrage …“, „Der offizielle OpenAI-Report …“ | `beleg` wird nicht mehr vorgegeben |

![Links jeweils alt, rechts neu](qualitaet-2812-render.jpg)

Nicht prüfbar: ob Untertitel und Stimme in echten Videos zeitlich passen. `props.json` und `voice.mp3` fehlen in den gesicherten Läufen. Niemand hat den Ton angehört.

## Was offen bleibt

- **Wirkung auf echte Noten.** Try AI kam in den Protokollen der Woche nie über 7. Bleibt das so, liegt es am Maßstab des einen Kritikers („harsh“, ohne Ankerpunkte). Das ist eine Produktentscheidung, ich habe Skala und Grenze nicht verändert.
- **Unklarer Versand:** Antwortet die Plattform nicht eindeutig, bleibt der Termin gesperrt, bis ihn jemand mit der Plattform abgleicht.
- **Modellausfälle** durch Gratislimits kann der Code nur begrenzen, nicht verhindern.
- **Doppelbilder** werden nur bei gleicher Datei erkannt, nicht bei ähnlichem Motiv.

@@OFFEN_REVIEW@@

## Vorschlag für die nächste Abnahme

1. Diff ansehen und Merge freigeben. Vorher den Zweig auf den aktuellen `main` bringen, dort liegen neuere Zustands-Commits.
2. Je Kanal ein Entwurf mit `GF_POSTEN=0`. Das verbraucht Modell- und Stimmenkontingent, deshalb nur mit deinem Okay.
3. Prüfen: zugewiesener Einstiegstyp, vier Einzelnoten, Titelbild, Untertitel mit Ton.
4. Erst danach ein regulärer Termin mit Veröffentlichung und Kontrolle auf der Plattform.

Hilfreich dafür, aber eine Änderung am Workflow: `props.json`, `voice.mp3` und das Protokoll jedes Versuchs mitsichern.

## Selbst prüfen

@@BEFEHLE@@
