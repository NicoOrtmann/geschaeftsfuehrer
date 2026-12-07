---
name: hook-schreiben
description: Schreibt Hooks (erste 3 Sekunden, erste Caption-Zeile, Karussell-Cover, Titel) für Kurzvideos und Posts. Bei "Hook", "Einstieg", "Opener", "erste Sekunden", "Video startet lahm", "scroll stopper", "hook ideas". Nicht für ganze Skripte (kurzvideo-skript) und nicht für Captions (caption-und-carousel).
---

# Hook schreiben

Der Hook ist die wichtigste Zeile jedes Posts. Er öffnet eine Lücke (Neugier, Spannung, Einsatz, Widerspruch), die nur schließt, wer weiterschaut. Er ist ein Versprechen: Das Video muss es einlösen, sonst gewinnt man den Tap und verliert Watch-Time.

## Ablauf

1. **Format und Grenze klären.**
   - Video: erste 1-3 Sekunden über drei Kanäle gleichzeitig (Bild, gesprochener Satz, Text im Bild). Muss auch stumm funktionieren.
   - Caption: eine Zeile vor dem "mehr" (Instagram etwa 125 Zeichen).
   - Karussell: Slide 1 ist der Hook und verspricht das Wischen.
   - Titel (YouTube Shorts): Keyword plus Neugier, kurz.
2. **Hook im Material suchen, nicht erfinden.** Frage: Was ist das Überraschendste, Teuerste, Konkreteste, Meinungsstärkste oder Wiedererkennbarste im Video? Das ist der Rohstoff. Gibt es nichts davon, ist das ein Inhaltsproblem: sag es und schärfe das Video, statt einen Hook zu bauen, den der Inhalt nicht trägt.
3. **5-8 Kandidaten mit verschiedenen Mechanismen schreiben** (Tabelle unten). Nicht zehnmal dieselbe Idee umformulieren.
4. **Bewerten** mit den 6 Prüffragen (unten). Die meisten Kandidaten sterben.
5. **Auf Format trimmen:** Wortzahl, Banner-Text, Sprechtempo. Frame 0, Banner und erster gesprochener Satz sagen denselben Satz.
6. **Liefern:** 2-3 Hooks aus verschiedenen Mechanismen, eine Empfehlung mit einem Satz Begründung. Für Video je Hook: Bild in Frame 0, Banner-Text, gesprochener Satz.

## Mechanismen

| Mechanismus | Muster | Beispiel (Try AI) |
|---|---|---|
| Ergebnis zuerst | Das Ende vorweg, Weg folgt | "Mein KI-Team hat dieses Spiel über Nacht gebaut" |
| Kaputt zuerst | Es geht schief, wie lösen wir es | "Mein Agent hat gerade alles gelöscht" |
| Gegenthese | Widerspruch zu dem, was alle glauben | "Du brauchst kein Abo für KI-Coding" |
| Einsatz/Kosten | Was steht auf dem Spiel | "Diese 1 Einstellung hat mich 3 Stunden gekostet" |
| Konkrete Zahl | Eine echte, prüfbare Zahl | "7 Minuten, null Zeilen selbst geschrieben" |
| Identität/Callout | Zielgruppe direkt ansprechen | "Wenn du neben der Schule etwas bauen willst" |
| Frage/Vorhersage | Zuschauer tippt mit | "Welches Auto gewinnt?" |
| Challenge/Timer | Frist erzeugt Spannung | "Ich gebe der KI 60 Sekunden" |
| Offene Schleife | Versprechen, das erst am Ende aufgeht | "Der letzte Schritt ändert alles" |

Die Beispiele sind Muster, keine geprüften Fakten: Zahlen und Ergebnisse nur nennen, wenn sie im echten Video stimmen. Kanalspezifische Hook-Typen A-E und Regeln für Try AI stehen in `try-ai-kanal` (nicht hier doppelt pflegen).

## Prüffragen (jede mit ja/nein)

1. Öffnet er eine echte Lücke, die ein Fremder schließen will?
2. Ist er konkret (Zahl, Ding, Ergebnis) statt vage?
3. Ist er wahr, und löst das Video ihn ein?
4. Passt er in die Grenze des Formats (Wörter, Sekunden, Zeichen)?
5. Funktioniert er stumm (Bild plus Text allein)?
6. Klingt er nach Nico, nicht nach Template ("Das Geheimnis, das dir keiner sagt")?

Unter 5 von 6 ja: verwerfen.

## Regeln

- Nie "Hey Leute, heute geht es um ...". Nie Logo oder Intro vor dem Hook.
- Kein Clickbait, der den Inhalt nicht liefert. Nichts erfinden.
- Kein Hook mit Angstmache oder Heilsversprechen bei sensiblen Themen (Geld, Gesundheit).
- Pro Test nur den Hook-Typ ändern, nicht gleichzeitig Thema und Schnitt (sonst lernt man nichts; siehe `analytics-review`).
- Gemessen wird die Hook-Rate (Anteil, der nach 3 Sekunden noch schaut). Zielwerte für Try AI stehen in `try-ai-kanal` Abschnitt 5.

## Abnahme

- 2-3 Hooks mit unterschiedlichem Mechanismus geliefert, einer empfohlen.
- Jeder gelieferte Hook besteht mindestens 5 der 6 Prüffragen.
- Bei Video: Frame 0, Banner und erster Satz benannt und im Kern identisch.

## Quellen/Ideen von

- social-media-skills `hook-writer` (MIT): Hook als Lücke und Versprechen, Hook aus dem Material ziehen, Mechanismen-Mix, Bewertung, mehrere Kandidaten.
- master `viral-content`: Hook-Formate (Frage, Claim, Pattern Interrupt, POV, Callout), Hook-Rate als Hauptzahl.
- master `try-ai-kanal`: Frame-0-Regel, Banner-Länge, Hook-Typen.
