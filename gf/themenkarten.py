"""Themenkarten (31.12.): kuratierte, belegte Themen statt freier Themenwahl - mit Faktentor.

gf/themenkarten.json: Liste von Karten (oder {"karten": [...]}), Schema je Karte:
id, kategorie, zielgruppe, hook, hook_bild, kern, fakten[{text, quelle, zitat_kurz}], wendung, nutzen, schluss,
bilder[{art: chat|liste|zahl|vergleich|wort|preis|telefon, inhalt}], geprueft_am, gueltig_bis, aus_brief.

Verbraucht ist eine Karte erst durch einen Eintrag in posted.json (auch mit offenem Ausgang; eine Ablehnung entfernt ihn).
Die Kategorie rotiert zusaetzlich ueber Entwuerfe und gf/karten_verlauf.json (gebaut, auch ohne Post)."""
import datetime, json, pathlib, re

ROOT = pathlib.Path(__file__).parent
DATEI = ROOT / "themenkarten.json"
VERLAUF = ROOT / "karten_verlauf.json"
PFLICHT = ("id", "kategorie", "zielgruppe", "hook", "kern", "wendung", "nutzen", "schluss", "geprueft_am", "gueltig_bis")
ARTEN = ("chat", "liste", "zahl", "vergleich", "wort", "preis", "telefon")
SPERRE_KATEGORIE = 3
WARNUNG_UNTER = 6


def _json(pfad, leer):
    try:
        return json.loads(pfad.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return leer


def laden():
    d = _json(DATEI, [])
    d = d.get("karten", []) if isinstance(d, dict) else d
    return [k for k in d if isinstance(k, dict)] if isinstance(d, list) else []


def gueltig(k, heute=None):
    heute = heute or datetime.date.today()
    if not all(isinstance(k.get(f), str) and k[f].strip() for f in PFLICHT):
        return False
    fakten, bilder = k.get("fakten"), k.get("bilder")
    if not (isinstance(fakten, list) and fakten and all(
            isinstance(f, dict) and str(f.get("text") or "").strip() and str(f.get("quelle") or "").strip() for f in fakten)):
        return False
    if not (isinstance(bilder, list) and bilder and all(isinstance(b, dict) and b.get("art") in ARTEN for b in bilder)):
        return False
    try:
        geprueft, bis = datetime.date.fromisoformat(k["geprueft_am"][:10]), datetime.date.fromisoformat(k["gueltig_bis"][:10])
    except ValueError:
        return False
    return geprueft <= heute <= bis


def _posted():
    return [v for v in _json(ROOT / "posted.json", {}).values() if isinstance(v, dict)]


def freie(heute=None):
    """Gueltige, unbenutzte Karten."""
    weg = {v.get("karte") for v in _posted()}
    return [k for k in laden() if gueltig(k, heute) and k["id"] not in weg]


def videos(konto=None):
    """Alle bekannten Karten-Videos (Posts, Entwuerfe, gebaut), aelteste zuerst, je Karte nur das juengste."""
    import serie
    alle = [v for v in _posted() + list(serie._entwuerfe().values()) if konto is None or v.get("konto") == konto]
    alle += _json(VERLAUF, [])
    neu = {}
    for i, v in enumerate(sorted((v for v in alle if isinstance(v, dict)), key=lambda v: str(v.get("zeit", "")))):
        neu[v.get("karte") or f"ohne-{i}"] = v
    return sorted(neu.values(), key=lambda v: str(v.get("zeit", "")))


def gesperrte_kategorien(konto=None):
    """Kategorien der letzten 3 Videos. Wie jede Sperre aus frueheren Erfolgen verfaellt sie (serie.FRIST_H)."""
    import serie
    return {str(v["kategorie"]).casefold() for v in videos(konto)[-SPERRE_KATEGORIE:] if v.get("kategorie") and serie.frisch(v)}


def waehlen(konto=None, heute=None, gesperrte_mechanismen=()):
    """-> (Karte, None) oder (None, Grund). Kein Rueckfall auf das alte Format."""
    import serie
    frei = freie(heute)
    if not frei:
        return None, "Themenkarten aufgebraucht oder abgelaufen - neue Karten in gf/themenkarten.json noetig"
    zu = gesperrte_kategorien(konto)
    kand = [k for k in frei if k["kategorie"].casefold() not in zu]
    if not kand:
        return None, f"{len(frei)} Themenkarten frei, aber alle in Kategorien der letzten {SPERRE_KATEGORIE} Videos"
    gebaut = {v.get("karte") for v in videos(konto)}
    kand.sort(key=lambda k: k["id"])
    kand.sort(key=lambda k: k["gueltig_bis"])
    kand.sort(key=lambda k: k["geprueft_am"], reverse=True)   # Frische zuerst
    kand.sort(key=lambda k: (k["id"] in gebaut, serie.mechanismus(k["hook"]) in gesperrte_mechanismen))
    return kand[0], None


def merken(karte, **mehr):
    v = _json(VERLAUF, [])
    v.append({"karte": karte["id"], "kategorie": karte["kategorie"],
              "zeit": datetime.datetime.now().isoformat(timespec="seconds"), **mehr})
    VERLAUF.write_text(json.dumps(v[-40:], indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- Faktentor
ZAHLWOERTER = {"zwei": "2", "drei": "3", "vier": "4", "fünf": "5", "sechs": "6", "sieben": "7", "acht": "8", "neun": "9",
               "zehn": "10", "elf": "11", "zwölf": "12", "zwanzig": "20", "dreißig": "30", "vierzig": "40", "fünfzig": "50",
               "hundert": "100", "tausend": "1000", "million": "1000000", "millionen": "1000000", "milliarde": "1000000000",
               "milliarden": "1000000000", "hälfte": "hälfte", "doppelt": "doppelt", "doppelte": "doppelt", "dreifach": "dreifach"}
MARKEN = {"chatgpt", "openai", "google", "gemini", "claude", "anthropic", "apple", "iphone", "android", "samsung", "microsoft",
          "copilot", "meta", "facebook", "instagram", "whatsapp", "tiktok", "snapchat", "youtube", "amazon", "alexa", "netflix",
          "spotify", "perplexity", "grok", "deepseek", "mistral", "telegram", "discord", "twitch", "paypal", "klarna", "temu",
          "shein", "ebay", "tesla", "nvidia", "europa", "deutschland", "österreich", "schweiz", "china", "usa"}
ALLGEMEIN = {"ki", "ai", "ok", "pdf", "usb", "app", "tv", "pc", "wlan"}
_ARTIKEL = {"der", "die", "das", "den", "dem", "des", "ein", "eine", "einen", "einem", "einer", "und", "oder", "du", "dein",
            "deine", "wenn", "dann", "so", "bei", "mit", "für", "auf", "in", "im", "am", "zum", "zur", "beim", "was", "wie",
            "wer", "warum", "kein", "keine", "nicht", "aber", "auch", "nur", "jede", "jeder", "jedes", "diese", "dieser"}
_WORT = re.compile(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß0-9\-]*")


def beleg_text(karte):
    """Nur die Fakten zaehlen als Beleg, nicht Hook oder Wendung."""
    return "\n".join(" ".join(str(f.get(x) or "") for x in ("text", "zitat_kurz", "quelle")) for f in karte.get("fakten") or [])


def zahlen(text):
    t = re.sub(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)(?![\d])", lambda m: m.group(1).replace(".", ""), str(text))
    out = {z.replace(",", ".") for z in re.findall(r"\d+(?:[.,]\d+)?", t)}
    return out | {ZAHLWOERTER[w] for w in re.findall(r"[a-zäöüß]+", t.lower()) if w in ZAHLWOERTER}


def _einheiten(text):
    t = str(text).lower()
    return {(z.replace(",", "."), "%" if e in ("%", "prozent") else "€") for z, e in
            re.findall(r"(\d+(?:[.,]\d+)?)\s*(%|prozent|€|euro)", t)}


def namen(text):
    """Vermutliche Eigennamen. Deutsch schreibt jedes Nomen gross, deshalb nur eindeutige Merkmale."""
    text = str(text)
    worte = _WORT.findall(text)
    alles_gross = text == text.upper()
    out = []
    for w in worte:
        teile = w.split("-")
        if w.lower() in MARKEN or any(t.lower() in MARKEN for t in teile):
            out.append(w)
        elif not alles_gross and any(re.search(r"[a-zäöüß][A-ZÄÖÜ]|^[A-ZÄÖÜ]{2,}$", t) and t.lower() not in ALLGEMEIN for t in teile):
            out.append(w)
    out += re.findall(r"\b[Ll]aut\s+(?:der |dem |den )?([A-ZÄÖÜ][\wÄÖÜäöüß\-]+)", text)
    if not alles_gross:   # zwei grosse Woerter hintereinander: Personen- und Ortsnamen
        for a, b in re.findall(r"\b([A-ZÄÖÜ][a-zäöüß]+) (?=([A-ZÄÖÜ][a-zäöüß]+)\b)", text):
            if a.lower() not in _ARTIKEL and b.lower() not in _ARTIKEL:
                out.append(f"{a} {b}")
    return list(dict.fromkeys(out))


def unbelegt(text, karte, erlaubt=()):
    """-> Liste von Gruenden: Zahlen und Namen, die in keinem Fakt der Karte stehen."""
    beleg = beleg_text(karte)
    klein, frei = beleg.lower(), {e.lower() for e in erlaubt}
    gruende = [f"Zahl {z} steht in keinem Fakt" for z in sorted(zahlen(text) - zahlen(beleg))]
    gruende += [f"{z} {e} steht so in keinem Fakt" for z, e in sorted(_einheiten(text) - _einheiten(beleg))
                if z in zahlen(beleg)]
    for n in namen(text):
        teile = [t for t in n.split() if t.lower() not in frei]
        # Ein Wortpaar gilt erst als fremder Name, wenn keines der beiden Woerter belegt ist.
        if teile and not any(t.lower() in klein or t.lower().rstrip("s") in klein for t in teile):
            gruende.append(f"Name '{n}' steht in keinem Fakt")
    return gruende


NEU_MARKER = re.compile(r"(?i)\b(plötzlich|auf einmal|nachher|danach|endlich|erst (?:mit|jetzt|dann)|"
                        r"mit (?:dem |diesem )?(?:trick|zusatz)|jetzt (?:kommt|kommen|nennt|steht|stehen|liefert|gibt)|"
                        r"dann (?:kommt|kommen|nennt|steht|stehen|liefert))\b")
_NICHT_ALS_NEU = {"trick", "zusatz", "antwort", "prompt", "plötzlich", "nachher", "danach", "endlich", "jetzt", "dann", "erst"}


def vergleich_ehrlich(zeilen, vorher, nachher=None):
    """Was als neu verkauft wird, darf im Vorher nicht schon stehen (31.12.: 'Plötzlich Guanciale, Pecorino' -
    die normale Antwort nannte beides). -> Liste von (Zeilenindex, Grund)."""
    alt = str(vorher or "").lower()
    befunde = []
    for i, z in enumerate(zeilen or []):
        m = NEU_MARKER.search(str(z))
        if not m or not alt:
            continue
        for w in _WORT.findall(str(z)):
            if len(w) < 4 or not w[0].isupper() or w.lower() in _NICHT_ALS_NEU or w.lower() in _ARTIKEL:
                continue
            stamm = re.sub(r"(en|n|e|s)$", "", w.lower()) if len(w) > 4 else w.lower()
            if stamm in alt:
                befunde.append((i, f"'{w}' wird als neu behauptet, steht aber schon im Vorher"))
    return befunde
