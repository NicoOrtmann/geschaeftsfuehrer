"""Nur Kategorien aus dem aktuellen Wochenbrief, niemals dessen Freitext."""
from datetime import date, timedelta
import re

KANAL = {"ai-tricks": "Try AI", "geschichte": "Echoes"}
TYPEN = {"ergebnis", "frage", "beleg", "geheimnis", "zahl", "warnung", "pov", "liste"}


def lesen(vault, heute, kanal):
    if kanal not in KANAL:
        return {}
    ordner = vault / "01 Inbox" / "Muse" / "Recherche"
    for tage in range(7):
        tag = date.fromisoformat(heute) - timedelta(days=tage)
        pfad = ordner / f"{tag} Hype-Recherche.md"
        try:
            if not pfad.is_file():
                continue
            if pfad.is_symlink() or not pfad.resolve().is_relative_to(vault.resolve()) or pfad.stat().st_size > 65536:
                return {}
            text = pfad.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError, RuntimeError):
            return {}
        teile = re.findall(r"^## Hook-Muster der Woche[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        if len(teile) != 1:
            return {}
        block = teile[0]
        marke = f"Muster {KANAL[kanal]}:"
        zeilen = [z for z in block.splitlines() if z.startswith(marke)]
        if len(zeilen) == 1:
            wahl = [w.strip() for w in zeilen[0][len(marke):].split(",")]
        elif not zeilen and kanal == "ai-tricks" and "**Ergebnis in Sekunde 1 (Try AI)." in block:
            wahl = ["ergebnis"]
        elif not zeilen and kanal == "geschichte" and "**Behauptung + Zahl im ersten Frame" in block and "History-Hooks" in block:
            wahl = ["zahl"]
        else:
            return {}
        if 1 <= len(wahl) <= 2 and set(wahl) <= TYPEN:
            return {"datum": tag.isoformat(), "muster": list(dict.fromkeys(wahl))}
        return {}
    return {}


def anwenden(info, erlaubt):
    """Einen zulässigen Vorschlag vorziehen. Die anderen Kandidaten bleiben erhalten."""
    if info:
        wahl = next((m for m in info["muster"] if m in erlaubt), None)
        info["vorgabe"] = wahl
        if wahl:
            erlaubt.insert(0, erlaubt.pop(erlaubt.index(wahl)))


def bericht(events):
    result = []
    for kanal, name in KANAL.items():
        events_k = [e for e in events if e.get("nische") == kanal and e.get("muse")]
        bevorzugt = [e for e in events_k if e["muse"].get("vorgabe")]
        passend = [e for e in bevorzugt if e["muse"].get("treffer") is True]
        gemeldet = sum(str(e.get("post", "")).startswith("gepostet") for e in passend)
        result.append(f"{name} · Brief in {len(events_k)} Versuchen, Vorgabe {len(bevorzugt)}, "
                      f"im fertigen Einstieg passend {len(passend)}, davon als gepostet gemeldet {gemeldet}")
    return "\n\n### Muse · Einstiegsmuster\n\n" + "\n\n".join(result)
