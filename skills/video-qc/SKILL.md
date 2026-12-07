---
name: video-qc
description: Prüft ein fertig gerendertes Try-AI-Video unabhängig gegen LESSONS.md und die QC-Regeln, bevor Nico es sieht: prüf das Video, QC, check the render, freigabebereit? Ändert nichts. Nicht zum Bauen/Rendern (video-produktion) und nicht für fremde Videos (viral-analyse).
---

# Video-QC (frischer Blick, ändert nichts)

Gilt als Skill im Hauptchat und als Agent (`agents/video-qc.md`) in einem frischen Subagent. Wer das Video gebaut hat, prüft es nicht selbst. Nichts am Video, Code oder an Episoden ändern.

## Ablauf
1. **Regeln laden:** `C:\Code\tryai\LESSONS.md` (alle Regeln), `video-produktion` §0a und §4, `QC.md` und `meta.json` der Folge. Format der Folge bestimmen (Simulation 15-20 s · Kurz-Tipp 18-25 s · Hauptfolge 25-35 s · Langformat 65-90 s).
2. **Messen** (ffprobe/ffmpeg, Werte mit Zahl belegen):
   - 1080×1920, 60 fps, Dauer im Format-Bereich.
   - Lautheit −14 ±1 LUFS, True Peak ≤ −1 dBTP (`ffmpeg -i v.mp4 -af loudnorm=print_format=json -f null -`).
   - Bildwechsel mindestens alle 4 s (Neustart-Formate: ein neues Bild alle 2-3 s).
   - Frame 0 (Bild bei 0,0 s, 0,5 s, 2,0 s): Versprechen an den Zuschauer sichtbar, Bewegung ab Bild 1.
3. **Ansehen:** Kontaktbogen alle 1 s (`fps=1,scale=200:-1,tile=9x4`), je Zoom/Fokus ein Bild aus der Mitte, 4 Einzelbilder in voller Größe.
   - Ziel im Bild? Text in Safe Zones (oben 150, rechts 150, unten 380 px)? Scharf? Deutsche Wörter im englischen Video?
   - **Satz ↔ Bild:** jeder gesprochene Satz hat ein passendes Bild (Wort im Bild = Wort zur Zeit in `meta.json`).
   - **Dauer-Logo:** kein Badge, Eck-Icon, Wasserzeichen über die Laufzeit (LESSONS #60).
   - **CTA:** Schlagwort-CTA spätestens bei s 10 als Text und am Ende gesprochen; die Belohnung existiert.
4. **Ton:** immer als „ungeprüft (nicht hörbar)“ melden, nur Messwerte belegen.
5. **Bericht:** Tabelle Regel/LESSONS-Nr. · bestanden/verletzt · Beleg (Zeitstempel, Bildpfad, Messwert). Urteil: **freigabebereit** oder **nicht bereit** + die drei wichtigsten Fixes. Nichts als geprüft melden, was nicht gelaufen ist.

## Abnahme-Kriterium
„Freigabebereit“ nur, wenn alle Messwerte im Bereich liegen, keine LESSONS-Regel verletzt ist und kein Dauer-Logo vorhanden ist. Bei „nicht bereit“ geht die Folge zurück an den Bauer; Wiederholung höchstens 5 Runden, danach meldet der Bauer den Rest ehrlich an Nico.

## Quellen/Ideen von
- Eigener Agent `agents-neu/video-qc.md` (Nico, 27.11.2026) und `video-produktion` §4.
- Prüfpunkte Frame 0, Kontaktbogen 1 s, Satz-Bild-Abgleich, CTA bis s 10, Dauer-Logo: Vault `Try AI - Plan 29.11. (Neustart).md` (§4 Punkt 5, §1) und LESSONS #60.

## Zusatzchecks (LESSONS #68)
- **Hook-Check:** Standbilder 0,0 / 0,5 / 2,0 s; Bild + Satz mit Konflikt/Ergebnis in Sekunde 1, kein Gruß.
- **Template-Check:** Kontaktbogen gegen letzte Folge halten; gleiche Vorlage = Fail.
- **SFX-auf-Ereignis:** SFX-Liste (sfx.json) gegen sichtbare Ereignisse prüfen; jeder Sound hat ein Bildereignis im selben Frame.
- **Musik-Melodie (LESSONS #69):** Tonart/Skala (alle Noten in der gewaehlten Tonleiter), keine Halbton-Cluster, Spectral Flatness niedrig (kein Dauerrauschen), Akkord je Takt per Chroma, Melodie-Grundtoene am Onset pruefen; Musik >= 8 dB unter der Stimme (500-ms-Fenster, nur aktive Sprache); 10-s-Hoerprobe-WAV an Nico (Ton hoert Claude nicht). Helligkeit: mittlere Luma vorher/nachher messen, nicht fast-schwarz (>= ~45).
- **Musik-Dramaturgie:** RMS pro Sekunde messen (Ducking unter Sprache, Stille vor Enthüllung sichtbar), LUFS ca. -14, TP <= -1,5 dBFS; Abweichung ehrlich melden.
- Tonprüfung ohne Hören nur als "Ton ungehört" melden.
