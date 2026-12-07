# Geschäftsführer (FreeLLM)

Läuft komplett in GitHub Actions, dein PC wird nicht gebraucht.

## Ablauf pro Tag (Berlin-Zeit)
| Zeit | Was |
|---|---|
| 06:17 | **Plan**: Geschäftsführer liest Ziele + Regeln aus dem Vault und die Views, legt pro Kanal Anzahl, ein Experiment und eine Themenrichtung fest. Danach erste **Produktion**. |
| 14:37 | zweite **Produktion** |
| 20:47 | **Tagesbericht** in den Vault (`02 Projekte/00 Aktiv/Geschaeftsfuehrer/Berichte/`) |
| So 19:07 | **Lernen**: Views → schreibt eigene Regeln neu (`gf/regeln/`) |

## Eine Produktion (pro Kanal)
Themen-Kritiker → Rechercheur (Wikipedia) → Autor (3 Varianten) → 4 Kritiker → Chefredakteur → Faktenprüfer (bis 3 Runden)
→ Bild-Regie + Bild-Kritiker (Wikimedia Commons, sonst Pollinations `zimage`) → Stimmen (Kokoro + Gemini TTS, Hör-Kritiker wählt)
→ Render (Schnitt ~2,5 s, Zoom, Musik, Untertitel) → Video-Kritiker mit Augen ersetzt schlechte Bilder, Note < 6 = nicht posten
→ Posten über Zernio.

## Einrichten (einmal)
1. FreeLLMAPI-Dashboard → Keys → Export → JSON speichern.
2. `py tools\secrets_einrichten.py <export.json>` (zeigt keine Keys an).
3. Actions → „Geschaeftsfuehrer (FreeLLM)“ → Run workflow, `posten = 0` zum Testen.

## Rollen
- **Nico**: Ziele im Vault, Freigaben, Keys.
- **Claude (CEO)**: baut und verbessert das System, Wochenkontrolle.
- **FreeLLM (Geschäftsführer)**: Tagesgeschäft, beliebig viele Prüfrunden.
- **Codex/Claude Code**: größere Code-Umbauten nach Spec.
