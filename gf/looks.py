"""S3 (13.12.2026): Looks, Cover-Layouts, Musik-Pool und Lautheit.

Auswahl rein per Code und Gedaechtnis (serie.gedaechtnis = posted.json + bei GF_POSTEN=0 lokale Entwuerfe, also
neustartfest; leere Historie ist erlaubt):
- Look: nie der Look des letzten Videos; unter den uebrigen der am laengsten ungenutzte (nie benutzt zuerst),
  Gleichstand per Zufall. Bei 3 Looks enthaelt damit jede Folge von 3 Videos alle drei Looks.
- Cover: nicht aus den letzten 2; passend zum Hook (Layout 'zahl' nur mit Ziffer, 'frage' nur mit '?'), sonst
  der am laengsten ungenutzte.
- Musik: aus gf/musik_pool.json (nur Eintraege mit belegter Lizenz und vorhandener Datei), nicht aus den letzten 4.
"""
import json, os, pathlib, random, re, subprocess

G = pathlib.Path(__file__).resolve().parent
REGISTRY = G / "looks.json"
POOL = G / "musik_pool.json"
STUDIO = G.parent / "studio"
LIZENZEN_OK = ("eigen", "cc0", "public domain", "gemeinfrei")   # Musik: nur ohne Auflagen (CC-BY braeuchte Nennung im Video)
SPERRE_COVER = 2
SPERRE_MUSIK = 4
LUFS_ZIEL, TP_ZIEL = -14.0, -1.5


def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def aktiv(nische):
    r = registry()
    return bool(r.get("aktiv", {}).get(nische)) and nische in r.get("kanaele", {})


def _zuletzt(frueher, feld):
    """{wert: index des letzten Vorkommens} (hoeher = juenger)."""
    out = {}
    for i, e in enumerate(frueher or []):
        w = e.get(feld)
        if w:
            out[w] = i
    return out


def _lru(kandidaten, zuletzt, rng):
    """Am laengsten ungenutzt zuerst (nie benutzt = -1), Gleichstand zufaellig."""
    kandidaten = list(kandidaten)
    rng.shuffle(kandidaten)
    return sorted(kandidaten, key=lambda k: zuletzt.get(k, -1))


def look_waehlen(nische, frueher, rng=None):
    rng = rng or random.Random()
    looks = list(registry()["kanaele"][nische]["looks"])
    letzter = frueher[-1].get("look") if frueher else None   # Altbestand (S2-Themes wie 'creme') sperrt nichts
    frei = [x for x in looks if x != letzter]
    return _lru(frei, _zuletzt(frueher, "look"), rng)[0]


def cover_passt(layout, hook, cfg):
    braucht = (cfg or {}).get("braucht")
    if braucht == "zahl":
        return bool(re.search(r"\d", hook or ""))
    if braucht == "frage":
        return "?" in (hook or "")
    return True


def cover_waehlen(nische, frueher, hook, rng=None):
    rng = rng or random.Random()
    covers = registry()["kanaele"][nische]["cover"]
    gesperrt = {e.get("cover") for e in (frueher or [])[-SPERRE_COVER:] if e.get("cover")}
    frei = [c for c in covers if c not in gesperrt] or list(covers)
    passend = [c for c in frei if cover_passt(c, hook, covers[c])] or [c for c in frei if not covers[c].get("braucht")] or frei
    return _lru(passend, _zuletzt(frueher, "cover"), rng)[0]


def _datei_ok(m):
    """Datei da und nicht abgeschnitten. Re-Review: kein Hash-Vergleich - ffmpeg anderer Plattformen erzeugt andere Bytes;
    der Hash im Manifest belegt nur die lokal erzeugte Fassung. Mindestgroesse: halbe Manifest-Groesse."""
    f = STUDIO / "public" / m.get("datei", "")
    if not f.exists() or f.stat().st_size == 0:
        return False
    return f.stat().st_size >= int(m.get("bytes") or 1) // 2


def musik_sicherstellen():
    """Die Pool-Stuecke sind selbst erzeugt und nicht im Repo (23 MB): fehlen Dateien, deterministisch neu erzeugen (~25 s)."""
    try:
        alle = [m for v in json.loads(POOL.read_text(encoding="utf-8")).values() for m in v]
    except (OSError, ValueError):
        return
    if any(not _datei_ok(m) for m in alle):
        import musik_pool
        musik_pool.main(schreiben=False)   # versioniertes Manifest in der Cloud nicht umschreiben


def pool(nische):
    """Belegbar nutzbare Musik: Datei vorhanden, Lizenz ohne Auflagen, Herkunft dokumentiert. -> (nutzbar, luecken)"""
    musik_sicherstellen()
    try:
        alle = json.loads(POOL.read_text(encoding="utf-8")).get(nische, [])
    except (OSError, ValueError):
        alle = []
    ok, luecken = [], []
    for m in alle:
        grund = None
        if not _datei_ok(m):
            grund = "Datei fehlt oder beschaedigt"
        elif str(m.get("lizenz", "")).lower() not in LIZENZEN_OK:
            grund = f"Lizenz '{m.get('lizenz')}' nicht ohne Auflagen"
        elif not m.get("herkunft"):
            grund = "Herkunft nicht dokumentiert"
        (luecken.append((m.get("datei"), grund)) if grund else ok.append(m))
    return ok, luecken


def musik_waehlen(nische, frueher, look=None, rng=None):
    rng = rng or random.Random()
    ok, _ = pool(nische)
    if not ok:
        return None
    gesperrt = {e.get("musik") for e in (frueher or [])[-SPERRE_MUSIK:] if e.get("musik")}
    frei = [m for m in ok if m["datei"] not in gesperrt] or ok
    passend = [m for m in frei if look in (m.get("looks") or [])] or frei   # Stimmung passend zum Look, wenn moeglich
    return _lru([m["datei"] for m in passend], _zuletzt(frueher, "musik"), rng)[0]


def waehlen(nische, frueher, hook, rng=None):
    """-> {look, komposition, cover, musik} fuer ein neues Video."""
    rng = rng or random.Random()
    look = look_waehlen(nische, frueher, rng)
    cfg = registry()["kanaele"][nische]["looks"][look]
    return {"look": look, "komposition": cfg["komposition"], "cover": cover_waehlen(nische, frueher, hook, rng),
            "musik": musik_waehlen(nische, frueher, look, rng)}


def cta_wort_check(wort, frueher):
    """Passender Keyword-CTA: Wort vorhanden, 3-14 Zeichen, nicht dasselbe wie in den letzten 2 Videos."""
    w = str(wort or "").strip().upper()
    if not (3 <= len(w) <= 14):
        return f"CTA-Wort '{w}' fehlt oder hat nicht 3-14 Zeichen (Laenge)"
    alt = [str(e.get("cta_wort") or "").upper() for e in (frueher or [])[-2:]]
    if w in alt:
        return f"CTA-Wort '{w}' wie in einem der letzten 2 Videos"
    return None


def ton_pfad(name, kanal_ordner, look=None, nische=None):
    """S3: Klang je Look. Die Registry tauscht Standard-Klaenge ('whoosh') gegen Look-Signaturen ('s3:holz' = selbst erzeugt
    in studio/public/sfx_s3, sonst Name im Kanal-Ordner). -> relativer Pfad unter public oder None, wenn die Datei fehlt."""
    name0 = name
    if look and nische:
        name = registry()["kanaele"].get(nische, {}).get("looks", {}).get(look, {}).get("sfx_tausch", {}).get(name, name)
    if name.startswith("s3:"):
        import sfx_pool
        rel = f"sfx_s3/{name[3:]}.mp3"
        if not (STUDIO / "public" / rel).exists():
            sfx_pool.main()
    else:
        rel = f"{kanal_ordner}{name}.mp3"
    if (STUDIO / "public" / rel).exists():
        return rel
    return f"{kanal_ordner}{name0}.mp3" if (STUDIO / "public" / f"{kanal_ordner}{name0}.mp3").exists() else None


def lautheit_messen(video):
    """-> (LUFS integriert, True Peak dBTP) oder (None, None)."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", f"loudnorm=I={LUFS_ZIEL}:TP={TP_ZIEL}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr or "")
    if not m:
        return None, None
    d = json.loads(m.group(0))
    return float(d["input_i"]), float(d["input_tp"])


def lautheit_normalisieren(video):
    """Zwei-Pass-loudnorm auf -14 LUFS / -1,5 dBTP, Bild bleibt unangetastet (-c:v copy). -> (vorher, nachher) LUFS.
    Video-QC 13.12.: S2-Entwurf lag bei -20,2 LUFS."""
    video = pathlib.Path(video)
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", f"loudnorm=I={LUFS_ZIEL}:TP={TP_ZIEL}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr or "")
    if not m:
        raise RuntimeError("Lautheit: Messung fehlgeschlagen")
    d = json.loads(m.group(0))
    if not re.match(r"^-?\d", str(d.get("input_i", ""))):   # stumm (-inf): nichts zu normieren, nur warnen
        print(f"  Lautheit: Messwert {d.get('input_i')} -> uebersprungen (stumme Tonspur?)")
        return None, None, None
    tmp = video.with_name(video.stem + ".norm.mp4")
    flt = (f"loudnorm=I={LUFS_ZIEL}:TP={TP_ZIEL}:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
           f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    q = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-c:v", "copy", "-af", flt,
                        "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if q.returncode or not tmp.exists():
        raise RuntimeError("Lautheit: " + (q.stderr or "")[-300:])
    os.replace(tmp, video)
    nach, tp = lautheit_messen(video)
    return float(d["input_i"]), nach, tp


# ---------------------------------------------------------------- Text auf Bildschirm: ehrlich und in Kanalsprache
TEXTE = {"de": {"kommentiere": "KOMMENTIERE", "vorher": "VORHER", "nachher": "NACHHER", "mit": "Mit Trick", "ohne": "Normal"},
         "en": {"kommentiere": "COMMENT", "vorher": "BEFORE", "nachher": "AFTER", "mit": "With the trick", "ohne": "Normal"}}


def texte(sprache):
    return TEXTE.get(sprache or "en", TEXTE["en"])


def skript_ehrlich(zeilen, antwort_normal, antwort_trick, prompts=()):
    """Try AI (Video-QC 13.12.: Sprecher sagte 'nur Zucker', die Antwort enthielt mehr). Messbare Aussagen ueber die
    Antworten muessen in ihnen stehen: Zitate in Anfuehrungszeichen und Zahlen. -> Liste von Befunden (leer = ok)."""
    antworten = [str(antwort_normal or ""), str(antwort_trick or "")]
    quelle = " ".join(antworten + [str(p) for p in prompts]).lower()
    zahlen_ok = set(re.findall(r"\d+", quelle)) | {str(len(x)) for x in antworten}
    befunde = []
    for i, z in enumerate(zeilen or []):
        if i == len(zeilen) - 1:   # CTA-Zeile
            continue
        z = str(z)
        # Review 13.12.: Apostroph (it's, didn't) ist kein Anfuehrungszeichen
        zitate = re.findall(r"[\"„“»«”]([^\"„“»«”]{3,60})[\"“”»«]", z)
        for q in zitate:
            q2 = q.lower().strip(" .,!?")
            if q2 not in quelle:
                befunde.append(f"Zeile {i + 1}: Zitat „{q}“ steht in keiner Antwort")
            elif re.search(r"\b(nur|only|allein|just)\s*[\"„“»«”]\s*" + re.escape(q), z, re.I) or \
                    re.search(re.escape(q) + r"\s*[\"“”»«]\s*(allein|only)\b", z, re.I):
                # Video-QC 13.12. („nur Zucker“): Nur-Aussage direkt am Zitat ist falsch, wenn die gemeinte Antwort mehr enthaelt.
                # Gemeinte Antwort: 'normal/vorher/ohne' -> normale, 'trick/mit/nachher' -> Trick, sonst jede, die das Zitat enthaelt
                if re.search(r"\b(normal\w*|vorher|ohne|before|without)\b", z, re.I):
                    traeger = [antworten[0]]
                elif re.search(r"\b(trick|mit|nachher|with|after)\b", z, re.I):
                    traeger = [antworten[1]]
                else:
                    traeger = [x for x in antworten if q2 in x.lower()]
                if any(q2 in x.lower() and len(x.strip()) > len(q2) + 25 for x in traeger):
                    befunde.append(f"Zeile {i + 1}: „nur {q}“, die Antwort enthaelt aber mehr")
        # Zahlen nur, wenn die Zeile ueber die Antworten spricht (Review: „in 30 Sekunden“ ist keine Antwort-Aussage)
        # Re-Review: 'gibt/sagt' sind zu haeufig ('Es gibt 100 Prozent ...') -> nur eindeutige Antwort-/Zaehlwoerter
        if re.search(r"\b(antwort\w*|answer\w*|zeichen|characters|w[oö]rter|words)\b", z, re.I):
            for n in re.findall(r"\b\d+\b", z):
                if n not in zahlen_ok and len(n) > 1:
                    befunde.append(f"Zeile {i + 1}: Zahl {n} steht in keiner Antwort")
    return befunde
