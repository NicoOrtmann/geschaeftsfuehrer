# Echoes · Themen-Hook nach Belegfehler einmal neu formulieren

Basis a422743. Die lokalen Läufe um 23:38 und 00:04 zeigen überzogene Themen-Hooks, obwohl zum Ereignis ein passender Wikipedia-Artikel vorliegt.

## Verhalten

- Im Produktionspfad der Echoes-Recherche bleibt der dokumentierte Artikel erhalten, wenn nur die Hook-Kernaussage scheitert. Eine fehlende oder unpassende Quelle läuft wie bisher in die Ersatzthemenwahl.
- Eng verwandte, wörtliche Belegstellen aus demselben Artikel und ohne Dementi/Zweifel gehen an den Korrektor. Er darf genau einen englischen Hook mit höchstens zehn Wörtern liefern. Titel, URL und dokumentiertes Ereignis bleiben erhalten.
- Der Korrekturversuch läuft erneut durch `beleg.pruefe_hook`. Für die Neufassung sind ein ausdrücklich positives Prüferurteil und verifizierte wörtliche Zitate Pflicht. Der Prüfer wählt die Zitate per Nummer, damit Wortlaut und Zahlen erhalten bleiben. Bei fehlender Grundlage, Modellfehler, leerer oder erneut unbewiesener Zeile bleibt die bestehende Ablehnung aktiv.
- Nach erfolgreicher Prüfung verlangt das Faktenblatt für den korrigierten Hook mindestens drei verschiedene vollständige Quellsätze. Abkürzungen und Initialen zählen nicht als Satzende. Modellfreitext aus offenen Punkten bleibt bei reparierten Hooks außerhalb des Faktenblatts. Erst dann geht der neue Hook aus der Recherche an Bildprüfung, Autor und Seriengedächtnis. Direkte Prüfer-Aufrufe, der gesprochene Skript-Hook, Quellen- und Bildsperren sowie Try AI behalten ihr Verhalten.

## Abnahme

Test zuerst: `py -B tests/test_echoes_hook_reparatur.py` reproduziert den alten Abbruch und prüft Annahme, Einmaligkeit, Verwerfung einer Neufassung, fehlende Quellen und Quellbelege. Bestehende S1/S2-Suiten bleiben unverändert. Mary Celeste, Aal-Falschpositiv, Dementi und unbelegter Zusatz werden mitgeprüft. Keine Abhängigkeiten, kein Push, keine Workflow-Änderung.
