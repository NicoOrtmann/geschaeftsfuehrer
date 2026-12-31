"""Themenkarten (31.12.): kuratierte, belegte Themen statt freier Themenwahl - mit Faktentor.

gf/themenkarten.json: Liste von Karten (oder {"karten": [...]}), Schema je Karte:
id, kategorie, zielgruppe, hook, hook_bild, kern, fakten[{text, quelle, zitat_kurz}], wendung, nutzen, schluss,
bilder[{art: chat|liste|zahl|vergleich|wort|preis|telefon, inhalt}], geprueft_am, gueltig_bis, aus_brief.

Verbraucht ist eine Karte erst durch einen Eintrag in posted.json (auch mit offenem Ausgang; eine Ablehnung entfernt ihn).
Die Kategorie rotiert zusaetzlich ueber Entwuerfe und gf/karten_verlauf.json (gebaut, auch ohne Post)."""
import datetime, hashlib, json, os, pathlib, re

ROOT = pathlib.Path(__file__).parent
DATEI = ROOT / "themenkarten.json"
VERLAUF = ROOT / "karten_verlauf.json"
PFLICHT = ("id", "kategorie", "zielgruppe", "hook", "kern", "wendung", "nutzen", "schluss", "geprueft_am", "gueltig_bis")
ARTEN = ("chat", "liste", "zahl", "vergleich", "wort", "preis", "telefon")
SPERRE_KATEGORIE = 3
START = ("ram-preis-ki", "heisse-quellen-erfunden", "ki-stimme-codewort")   # Auftraggeber 31.12.: die ersten drei Videos
AKTUELL = "neu_diese_woche"   # laeuft ab: bevorzugen, aber nie zweimal hintereinander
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


def heute():
    """Ablaufdaten gelten in Berlin, nicht in der Zeitzone des Rechners (Cloud: UTC)."""
    import termine
    return datetime.datetime.now(termine.BERLIN).date()


def freigabe_hash(k):
    """Bindet die Freigabe an genau diesen Wortlaut: Sprechtext, Caption, Fakten, Bilder und ihre Zuordnung."""
    teile = [k.get(x) for x in ("skript", "caption", "fakten", "bilder", "bild_plan", "nachgestellt")]
    return hashlib.sha256(json.dumps(teile, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def hat_skript(k):
    z = k.get("skript")
    return (isinstance(z, list) and len(z) >= 3 and all(isinstance(x, str) and x.strip() for x in z)
            and isinstance(k.get("caption"), str) and bool(k["caption"].strip()))


def freigegeben(k):
    return hat_skript(k) and k.get("freigabe") == freigabe_hash(k)


def gueltig(k, am=None):
    am = am or heute()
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
    return geprueft <= am <= bis


def _posted():
    return [v for v in _json(ROOT / "posted.json", {}).values() if isinstance(v, dict)]


def bereit(am=None):
    """Gueltig, unbenutzt, mit Sprechtext. Stimmt die Freigabe nicht, sperrt der Bau hart."""
    weg = {v.get("karte") for v in _posted()}
    return [k for k in laden() if gueltig(k, am) and hat_skript(k) and k["id"] not in weg]


def freie(am=None):
    """Was wirklich noch erscheinen kann - fuer die Vorratswarnung."""
    return [k for k in bereit(am) if freigegeben(k)]


def upload_sperre(script, caption_datei):
    """Direkt vor dem Upload: Karte noch gueltig, Freigabe passt, gesprochen und beschriftet wird der freigegebene Wortlaut."""
    k = next((k for k in laden() if k.get("id") == script.get("karte")), None)
    if not k or not gueltig(k):
        return "Themenkarte fehlt oder ist abgelaufen"
    if not freigegeben(k) or script.get("zeilen") != k["skript"] or not str(caption_datei).startswith(k["caption"] + "\n"):
        return "Themenkarte: Text weicht von der Freigabe ab"


def videos(konto=None, ohne_entwurf=None):
    """Alle bekannten Karten-Videos (Posts, Entwuerfe, gebaut), aelteste zuerst, je Karte nur das juengste."""
    import serie
    alle = [v for v in _posted() + list(serie._entwuerfe().values()) if konto is None or v.get("konto") == konto]
    alle += [v for v in _json(VERLAUF, []) if isinstance(v, dict) and not v.get("fehler")]
    if ohne_entwurf:
        alle = [v for v in alle if not (v.get("entwurf") and v.get("karte") == ohne_entwurf)]
    neu = {}
    for i, v in enumerate(sorted((v for v in alle if isinstance(v, dict)), key=lambda v: str(v.get("zeit", "")))):
        neu[v.get("karte") or f"ohne-{i}"] = v
    return sorted(neu.values(), key=lambda v: str(v.get("zeit", "")))


def gesperrte_kategorien(konto=None, ohne_entwurf=None):
    """Kategorien der letzten 3 Videos. Wie jede Sperre aus frueheren Erfolgen verfaellt sie (serie.FRIST_H)."""
    import serie
    return {str(v["kategorie"]).casefold() for v in videos(konto, ohne_entwurf)[-SPERRE_KATEGORIE:]
            if v.get("kategorie") and serie.frisch(v)}


def gescheitert():
    """Karten, die kuerzlich an einem Tor haengen blieben. Sie kommen zuletzt, sonst blockiert eine Karte jeden Termin."""
    import serie
    return {v.get("karte") for v in _json(VERLAUF, []) if isinstance(v, dict) and v.get("fehler") and serie.frisch(v)}


def waehlen(konto=None, am=None, gesperrte_mechanismen=()):
    """-> (Karte, None) oder (None, Grund). Kein Rueckfall auf das alte Format."""
    import serie
    alle = bereit(am)
    if not alle:
        return None, "Themenkarten aufgebraucht oder abgelaufen - neue Karten in gf/themenkarten.json noetig"
    # Der Wortlaut ist fest: ein gerade gesperrter Einstiegstyp wuerde erst am Tor scheitern.
    frei = [k for k in alle if serie.mechanismus(k["skript"][0]) not in gesperrte_mechanismen]
    if not frei:
        return None, f"{len(alle)} Themenkarten bereit, aber jeder Einstiegstyp ist gerade gesperrt (Hook-Rotation)"
    zu, kaputt = gesperrte_kategorien(konto), gescheitert()
    # Beim echten Posten behaelt die naechste vorgegebene Startkarte ihren Platz, auch wenn es von ihr schon einen Entwurf gibt.
    erste = next((k for i in START for k in frei if k["id"] == i), None)
    if (os.environ.get("GF_POSTEN", "1") == "1" and erste and erste["id"] not in kaputt
            and erste["kategorie"].casefold() not in gesperrte_kategorien(konto, erste["id"])):
        return erste, None
    kand = [k for k in frei if k["kategorie"].casefold() not in zu]
    if not kand:
        return None, f"{len(frei)} Themenkarten frei, aber alle in Kategorien der letzten {SPERRE_KATEGORIE} Videos"
    gebaut = {v.get("karte") for v in videos(konto)}
    letzte = videos(konto)[-1:]
    if letzte and str(letzte[0].get("kategorie")).casefold() == AKTUELL:
        kand = [k for k in kand if k["kategorie"] != AKTUELL] or kand
    kand.sort(key=lambda k: k["id"])
    kand.sort(key=lambda k: k["gueltig_bis"])
    kand.sort(key=lambda k: k["geprueft_am"], reverse=True)   # Frische zuerst
    kand.sort(key=lambda k: (k["id"] in gebaut, k["kategorie"] != AKTUELL))
    kand.sort(key=lambda k: START.index(k["id"]) if k["id"] in START else len(START))
    kand.sort(key=lambda k: k["id"] in kaputt)
    return kand[0], None


def _schreiben(eintraege):
    VERLAUF.write_text(json.dumps(eintraege[-60:], indent=1, ensure_ascii=False), encoding="utf-8")


def merken(karte, **mehr):
    """Ein fertiger Bau ersetzt den Vormerker aus beginnen()."""
    v = [e for e in _json(VERLAUF, []) if not (e.get("karte") == karte["id"] and e.get("offen"))]
    _schreiben(v + [{"karte": karte["id"], "kategorie": karte["kategorie"],
                     "zeit": datetime.datetime.now().isoformat(timespec="seconds"),
                     "entwurf": os.environ.get("GF_POSTEN", "1") != "1", **mehr}])


def beginnen(karte, **mehr):
    """Vor dem Bau als gescheitert vormerken: jeder Abbruch (auch Zeitgrenze) laesst die Karte nach hinten ruecken."""
    merken(karte, fehler=True, offen=True, **mehr)


def zuruecknehmen(karte):
    """Vormerker loeschen, wenn der Abbruch nichts mit der Karte zu tun hat (Zeichenlimit der Stimme)."""
    _schreiben([e for e in _json(VERLAUF, []) if not (e.get("karte") == karte["id"] and e.get("offen"))])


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


def texte(x):
    """Alle Zeichenketten in einem verschachtelten Kartenfeld."""
    if isinstance(x, dict):
        return [t for v in x.values() for t in texte(v)]
    if isinstance(x, (list, tuple)):
        return [t for v in x for t in texte(v)]
    return [str(x)] if isinstance(x, (str, int, float)) and not isinstance(x, bool) else []


def beleg_text(karte):
    """Freigegebene Aussagen der Karte: Fakten, Wendung, Nutzen, Schluss, Bildinhalte. Hook und Kern belegen nichts."""
    fakten = [" ".join(str(f.get(x) or "") for x in ("text", "zitat_kurz", "quelle")) for f in karte.get("fakten") or []]
    mehr = [str(karte.get(x) or "") for x in ("wendung", "nutzen", "schluss")]
    return "\n".join(fakten + mehr + [t for b in karte.get("bilder") or [] for t in texte(b.get("inhalt"))])


def zahlen(text):
    t = re.sub(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)(?![\d])", lambda m: m.group(1).replace(".", ""), str(text))
    out = {re.sub(r"\.0+$", "", z.replace(",", ".")) for z in re.findall(r"\d+(?:[.,]\d+)?", t)}
    worte = re.findall(r"[a-zäöüß]+", t.lower())
    worte += [w[:-3] for w in worte if w.endswith("mal") and w[:-3] in ZAHLWOERTER]   # 'sechsmal'
    return out | {ZAHLWOERTER[w] for w in worte if w in ZAHLWOERTER}


def _einheiten(text):
    t = re.sub(r"(\d+) von 100\b", r"\1 prozent", str(text).lower())   # '97 von 100' = '97 Prozent'
    return {(z.replace(",", "."), "%" if e in ("%", "prozent") else "€") for z, e in
            re.findall(r"(\d+(?:[.,]\d+)?)\s*(%|prozent|€|euro)", t)}


def namen(text):
    """Vermutliche Eigennamen. Deutsch schreibt jedes Nomen gross, deshalb nur eindeutige Merkmale."""
    text = str(text)
    worte = _WORT.findall(text)
    alles_gross = text == text.upper()
    out = []
    for w in worte:
        for t in w.split("-"):   # 'ChatGPT-Abo': zu belegen ist der Name, nicht das zusammengesetzte Wort
            if t.lower() in MARKEN or (not alles_gross and t.lower() not in ALLGEMEIN
                                       and re.search(r"[a-zäöüß][A-ZÄÖÜ]|^[A-ZÄÖÜ]{2,}$", t)):
                out.append(t)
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
    ganz = re.sub(r"\b(\d+) von 100\b", r"\1 Prozent", str(text))
    gruende = [f"Zahl {z} steht in keinem Fakt" for z in sorted(zahlen(ganz) - zahlen(beleg))]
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


# ---------------------------------------------------------------- Einschraenkungen duerfen nicht wegfallen
_FUELL = {"diese", "dieser", "dieses", "einen", "einem", "einer", "anderen", "darin", "waren", "wurde", "wurden", "haben", "hatte",
          "nicht", "schon", "immer", "etwa", "rund", "dazu", "damit", "dafür", "dabei", "werden", "können", "kommt", "deine", "deinen"}


def _saetze(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", str(text)) if s]


def einschraenkungen(karte):
    """-> [(Aussagen, Pflichtmuster, Name, woertlicher Satz mit der Einschraenkung)]"""
    fakten = [str(f.get("text") or "") for f in karte.get("fakten") or []]
    quellen = fakten + [str(karte.get(x) or "") for x in ("wendung", "nutzen")]
    kurz = [str(karte.get(x) or "") for x in ("hook", "kern")]
    out = []
    for voll in quellen:
        for satz in _saetze(voll):
            namen_ = re.findall(r"\b[Ll]aut (?:dem |der |den )?(?:Sender )?([A-Z0-9][\w\-]*)", satz)
            namen_ += re.findall(r"^([A-Z][\w\-]+) (?:sagt|nennt)\b", satz)
            for x in namen_:
                n = re.escape(x)
                muster = rf"(?i)\blaut (?:dem |der |den )?(?:sender )?{n}|\b{n}\b[^.!?]{{0,20}}\b(?:sagt|nennt|meldet|zufolge|schätzt)|\b(?:sagt|nennt|meldet) {n}"
                aussage = re.sub(rf"(?i)\b[Ll]aut (?:dem |der |den )?(?:Sender )?{n}|^{n} (?:sagt|nennt)", " ", satz)
                out.append(([aussage], muster, f"laut {x}", voll))
            m = re.search(r"\bDas war (\d{4})", satz)
            if m:
                out.append(([voll.replace(satz, "")], m.group(1), f"Stand {m.group(1)}", voll))
            m = re.search(r"\bDer Test kam von (\w+) selbst", satz)
            if m:
                out.append((fakten[:2] + kurz, rf"(?i){m.group(1)}[^.!?]{{0,12}}selbst|test[^.!?]{{0,30}}von {m.group(1)}|{m.group(1)}[- ]test",
                            f"Test von {m.group(1)} selbst", satz))
            if re.search(r"rechtskräftig|Rechtskraft", satz) and "nicht bekannt" in satz:
                out.append(([f for f in fakten if re.search(r"entschied|Urteil|Gericht", f) and f != voll] + kurz, r"(?i)rechtskr",
                            "Rechtskraft nicht bekannt", voll))
            m = re.search(r"\bDer Fall ist aus (\w+)", satz)
            if m:
                out.append((fakten + kurz, r"(?i)kanad" if m.group(1) == "Kanada" else m.group(1), f"Fall aus {m.group(1)}", satz))
    return out


def _betrifft(zeile, aussagen):
    z = zeile.lower()
    for a in aussagen:
        for satz in _saetze(a):
            if any(re.search(rf"(?<![\d.,]){re.escape(n)}(?![\d])", z) for n in re.findall(r"\b\d{2,}\b", satz)
                   if not 1900 <= int(n) <= 2100):
                return True
            staemme = {w[:5].lower() for w in _WORT.findall(satz) if len(w) >= 5 and w.lower() not in _FUELL}
            if staemme and sum(s in z for s in staemme) >= min(2, len(staemme)):
                return True
    return False


def fehlende_einschraenkungen(zeilen, karte):
    """Kommt eine eingeschraenkte Aussage vor, muss die Einschraenkung irgendwo mitgesprochen werden.
    -> [(Zeilenindex, Name, woertlicher Kartensatz)]"""
    alles = " ".join(zeilen)
    out = []
    for aussagen, muster, name, satz in einschraenkungen(karte):
        if re.search(muster, alles):
            continue
        i = next((i for i, z in enumerate(zeilen) if _betrifft(z, aussagen)), None)
        if i is not None:
            out.append((i, name, satz))
    return out
