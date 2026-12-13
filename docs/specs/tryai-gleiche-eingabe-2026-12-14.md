# Try AI · Gleiche Eingabe für den A/B-Vergleich

Im lokalen Lauf vom 14.12. ab 00:23 beantwortete A die Aufgabe. B fragte nach fehlendem Eingangstext. Der Ideen-Chef durfte bislang beide Prompts separat formulieren.

Der Ideen-Chef liefert eine vollständige Grundaufgabe und genau eine ergänzende Trick-Anweisung. Der Server verwendet die unveränderte Grundaufgabe für A und hängt den Zusatz für B an. Ein separat generierter Alternativprompt wird nicht übernommen. Ein leerer oder mit Grundaufgabe und Zusatz überlanger Vorschlag wird wie bisher erneut geplant.

Die echten Antwortaufrufe, gleichsprachige Demo, Richter, Diversität, Skript- und Video-Sperren bleiben aktiv. Es wird keine Qualitätsgrenze gelockert. Die vorhandenen Felder `prompt_schlecht` und `prompt_gut` bleiben der Vertrag für die nachgelagerten Schritte.

Test zuerst: `py -B tests/test_tryai_gleiche_eingabe.py`. Der Test simuliert die widersprüchliche Antwort des Ideen-Chefs und prüft die tatsächlichen Argumente beider Aufrufe. Leere und überlange Erweiterungen bleiben gesperrt. Keine externen Änderungen.
