"""Remotion-Abteilung: FreeLLM schreibt den Regieplan (Beat pro Satz), Python prueft ihn gegen die Fakten
und rendert ihn mit der Vorlage studio/src/Echoes.tsx."""
import json, os, pathlib, re, shutil, subprocess, urllib.parse, wave
import numpy as np
import auto, beleg, gehirn, medien

STUDIO = pathlib.Path(__file__).parent.parent / "studio"
STEMPEL_EN = ["UNSOLVED", "TRUE STORY", "LEGEND", "DEBUNKED", "CLASSIFIED", "CONFIRMED", "MYSTERY"]
STEMPEL_DE = ["UNGEKLÄRT", "WAHRE GESCHICHTE", "LEGENDE", "WIDERLEGT", "GEHEIM", "BESTÄTIGT", "RÄTSEL"]
STEMPEL = STEMPEL_EN + STEMPEL_DE


def stempel_fuer(cfg):
    """12.12.: 'UNGEKLÄRT' erschien auf dem englischen Kanal -> nur Stempel in der Kanalsprache."""
    return STEMPEL_DE if (cfg or {}).get("sprache") == "de" else STEMPEL_EN
STARK = "gpt-oss-120b"


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower())


def regie(d, quelle, cfg, nische, kritik=None):
    prompt = (
        "You are the director of a TikTok history channel with a vintage case-file look (old newspaper headlines, archive photos, "
        "rubber stamps, an old map). For EACH spoken line choose ONE visual beat:\n"
        "- foto: an archive photo or reconstruction fills the screen (optional 'titel' = newspaper headline over it, max 4 words)\n"
        "- titel: a big newspaper headline (max 4 words) + optional 'unter' (max 5 words)\n"
        "- zahl: a big number that counts up; ONLY a number that literally appears in that line ('zahl' like '400' or '6 DAYS', "
        "'zahlKlein' = what it counts, max 4 words)\n"
        "- karte: an old map zooming onto the place (use at most once, early)\n"
        "- zitat: ONLY a quote copied word-for-word from the source text, with 'quelle' = who said/wrote it\n"
        "- wort: 2-4 punchy words copied EXACTLY from that line, slammed huge on screen one by one ('worte': [..]); use for the 1-2 most dramatic lines only\n"
        f"Optional 'stempel' on at most 2 lines, from: {stempel_fuer(cfg)}. Vary the beats: never 3 x the same type in a row, at least half fotos.\n"
        "For every line give 'hl': 1-2 key words copied exactly from that line (they get highlighted).\n"
        "Also: 'hook' (max 6 words, shown big in the opening second), 'jahr' (year of the event as integer, or null), "
        "'ort' (place, max 3 words), 'fall' (case label, max 3 words, e.g. 'STRASBOURG 1518'), "
        "'cta' = {'frage': short question viewers argue about (max 6 words), 'a': answer A (max 6 words), 'b': answer B (max 6 words)}.\n\n"
        + (f"THE VIDEO CRITIC REJECTED THE LAST CUT FOR: {kritik}\nFix exactly these points with different beat choices.\n\n" if kritik else "")
        + f"{beleg.quelle_teil(quelle, 3500)}\n\nLINES:\n" + "\n".join(f"{i}. {z}" for i, z in enumerate(d["zeilen"])) +
        '\n\nReturn ONLY JSON: {"hook": "", "jahr": 0, "ort": "", "fall": "", "cta": {"frage": "", "a": "", "b": ""}, '
        '"beats": [{"art": "foto", "titel": "", "unter": "", "stempel": "", "zahl": "", "zahlKlein": "", "zitat": "", "quelle": "", "worte": [], "hl": []}]}')
    r = {}
    for modell in (STARK, "auto:smart", "auto"):
        try:
            r = gehirn._json(auto.llm(prompt, system=gehirn.system_prompt(nische, cfg), model=modell), key="beats")
        except ValueError:
            r = {}
        if isinstance(r, list):          # manche Modelle liefern nur die Beat-Liste
            r = {"beats": r}
        if isinstance(r, dict) and isinstance(r.get("beats"), list) and r["beats"]:
            break
        print(f"  Echoes-Regie: unbrauchbare Antwort von {modell} -> neuer Versuch")
    r = r if isinstance(r, dict) else {}
    beats = [b if isinstance(b, dict) else {"art": "foto"} for b in (r.get("beats") or [])]
    while len(beats) < len(d["zeilen"]):
        beats.append({"art": "foto"})
    return r, beats[:len(d["zeilen"])]


def pruefen(r, beats, d, quelle_text, koord, cfg=None):
    """Regieplan gegen Fakten absichern: Zahlen muessen im Satz stehen, Zitate woertlich in der Quelle."""
    n_stempel, vorher = 0, []
    for i, (b, z) in enumerate(zip(beats, d["zeilen"])):
        art = b.get("art", "foto")
        if art == "zahl":
            ziffern = re.findall(r"\d[\d,]*", b.get("zahl", ""))
            if not ziffern or ziffern[0].replace(",", "") not in z.replace(",", ""):
                art = "titel" if b.get("titel") else "foto"
        if art == "zitat":
            if not b.get("zitat") or _norm(b["zitat"]) not in _norm(quelle_text):
                art = "foto"
        if art == "karte" and (not koord or "karte" in vorher):
            art = "foto"
        if art == "titel" and not b.get("titel"):
            art = "foto"
        if art == "wort":
            roh_w = b.get("worte") or []
            roh_w = roh_w.split() if isinstance(roh_w, str) else roh_w
            ws = [str(w).strip() for w in roh_w if len(str(w).strip()) >= 2][:4]
            if not (2 <= len(ws) <= 4) or not all(_norm(w) and _norm(w) in _norm(z) for w in ws) or vorher.count("wort") >= 2:
                art = "foto"
            else:
                b["worte"] = ws
        if art not in ("foto", "titel", "zahl", "karte", "zitat", "wort"):
            art = "foto"
        if len(vorher) >= 2 and vorher[-1] == vorher[-2] == art and art != "foto":
            art = "foto"
        b["art"] = art
        st = str(b.get("stempel") or "").upper().strip()
        b["stempel"] = st if st in stempel_fuer(cfg) and n_stempel < 2 else ""
        n_stempel += bool(b["stempel"])
        b["titel"] = str(b.get("titel") or "")[:34]
        vorher.append(art)
    jahr = r.get("jahr")
    try:
        jahr = int(jahr)
        if not (-3000 < jahr < 2026) or str(abs(jahr)) not in quelle_text:
            jahr = None
    except (TypeError, ValueError):
        jahr = None
    r["jahr"] = jahr
    return beats


def koordinaten(url):
    try:
        titel = urllib.parse.unquote(url.rsplit("/", 1)[-1]).replace("_", " ")
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "coordinates", "titles": titel, "redirects": 1})
        seite = next(iter(medien._get("https://en.wikipedia.org/w/api.php?" + q)["query"]["pages"].values()))
        c = (seite.get("coordinates") or [None])[0]
        return (c["lat"], c["lon"]) if c else None
    except Exception:
        return None


def sfx_dateien():
    ziel = STUDIO / "public" / "sfx"
    ziel.mkdir(parents=True, exist_ok=True)
    sr = 44100
    def schreib(name, x):
        if (ziel / name).exists():
            return
        x = (x / (np.abs(x).max() + 1e-9) * 0.9 * 32767).astype(np.int16)
        with wave.open(str(ziel / name), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(x.tobytes())
    rng = np.random.default_rng(3)
    t = np.arange(int(sr * 0.35)) / sr
    schreib("stempel.wav", np.sin(2 * np.pi * 70 * t) * np.exp(-t * 18) + 0.6 * rng.standard_normal(len(t)) * np.exp(-t * 60))
    t = np.arange(int(sr * 0.45)) / sr
    rausch = np.convolve(rng.standard_normal(len(t)), np.ones(30) / 30, "same")
    schreib("woosh.wav", rausch * np.sin(np.pi * t / t[-1]) ** 2)


def vorbereiten(d, woerter, grenzen, plan, regie_bild, cfg, nische, url, quelle, thema, kritik=None):
    """Erstellt den Beat-Plan. Liefert meta mit schnitte (bild|None, s, e), saetze, prompts, props-Grundlage."""
    koord = koordinaten(url) if url else None
    r, beats = regie(d, quelle, cfg, nische, kritik)
    beats = pruefen(r, beats, d, quelle, koord, cfg)
    import kritiker_check   # Nico 12.12.: Keyword-CTA (harte Sperre) ersetzt die A/B-Karte; Schlussbild = COMMENT WORT
    kw = kritiker_check.cta_wort((d.get("zeilen") or [""])[-1])
    if kw and beats:
        r["cta"] = None
        beats[-1] = {"art": "wort", "cta": True, "worte": ["KOMMENTIERE" if cfg.get("sprache") == "de" else "COMMENT", kw]}
    hl_woerter = {_norm(h) for b in beats for h in (b.get("hl") or []) if isinstance(h, str)}
    props_woerter = [{"s": round(s, 3), "e": round(e, 3), "t": w, "hl": _norm(w) in hl_woerter} for s, e, w in woerter]
    schnitte, saetze, prompts, roh = [], [], [], []
    MAX = 2.8
    pool = [p for p in dict.fromkeys(str(x) for x in plan_flat(plan) if str(x).endswith(".jpg")) if "_ki" in pathlib.Path(p).name or "_hand" in pathlib.Path(p).name or brauchbar(p)]
    nutzung = {}
    def naechstes(bevorzugt, zuletzt):
        """Jedes Bild hoechstens 2x im Video (Nico 08.12.: Statue 4x, Hund 3x war schlecht). Reihenfolge:
        eigene Bilder der Zeile -> frische Pool-Bilder -> eigene Bilder ein zweites Mal -> None (dann Grafik-Beat)."""
        for p in bevorzugt:
            if p in pool and p != zuletzt and p not in benutzt_hier and nutzung.get(p, 0) == 0:
                return p
        for p in pool:
            if p != zuletzt and nutzung.get(p, 0) == 0:
                return p
        for p in bevorzugt:
            if p in pool and p != zuletzt and nutzung.get(p, 0) < 2:
                return p
        for p in pool:   # 12.12.: freie Zweitnutzung aus dem ganzen Pool statt Textkarte (vorher 6 Wortkarten am Stueck)
            if p != zuletzt and nutzung.get(p, 0) < 2:
                return p
        return None
    zuletzt = None
    for i, b in enumerate(beats):
        s, e = grenzen[i], grenzen[i + 1]
        eigene = [str(p) for p in plan[i] if str(p).endswith(".jpg")]
        benutzt_hier = set()
        if i == len(beats) - 1 and r.get("cta"):
            roh.append(({"art": "cta"}, None, s, e)); continue
        if b.get("cta"):   # 12.12.: Keyword-CTA fuellt seine Zeile selbst (vorher Lueckenfueller mit fremden Woertern)
            roh.extend(cta_schluss(b, s, e)); continue
        if cfg.get("ki_bilder") is False and len(nutzung) < 6 and i > 0 and b["art"] != "foto":
            # Platz für echte Bilder auch bei vielen kurzen Grafikvorschlägen der Regie.
            if e - s >= 2.4:
                roh.append((b, None, s, s + 1.2))
                s += 1.2
            b = {"art": "foto"}
        t0 = s
        if b["art"] != "foto":
            g_e = min(e, s + 2.4) if e - s > 3.0 else e
            roh.append((b, None, s, g_e)); t0 = g_e
        n = max(1, round((e - t0) / MAX + 0.49)) if e - t0 > 0.3 else 0
        for k in range(n):
            a_, e_ = t0 + (e - t0) * k / n, t0 + (e - t0) * (k + 1) / n
            p = naechstes(eigene, zuletzt)
            if not p:   # kein frisches Bild mehr: starke Worte der Zeile statt Bild-Wiederholung
                worte = [w for w in (b.get("hl") or []) if isinstance(w, str)][:3]
                roh.append(({"art": "wort", "worte": worte} if worte else {"art": "titel", "titel": b.get("titel") or r.get("hook", "")[:30]}, None, a_, e_)); continue
            benutzt_hier.add(p); zuletzt = p; nutzung[p] = nutzung.get(p, 0) + 1
            erste = k == 0 and b["art"] == "foto"
            bildbeat = {**b, "art": "foto"} if erste else {"art": "foto", "titel": ""}
            if pathlib.Path(p).name.startswith("archiv_"):
                bildbeat["unter"] = "Archivkontext" if cfg.get("sprache") == "de" else "Archival context"
            roh.append((bildbeat, p, a_, e_))
    # Loop wie die Vorbilder (Black Dahlia, Woolpit): das letzte Foto ist wieder das erste -> Video laeuft nahtlos von vorn
    fotos = [i for i, (b, p, s, e) in enumerate(roh) if b.get("art") == "foto" and p]
    if cfg.get("ki_bilder") is not False and len(fotos) >= 4 and roh[fotos[0]][1] != roh[fotos[-1]][1]:
        b, _, s, e = roh[fotos[-1]]
        roh[fotos[-1]] = ({**b, "loop": True}, roh[fotos[0]][1], s, e)
    gestalten(roh, pool)
    for b, pfad, s, e in roh:
        schnitte.append((pfad, s, e))
        satz = next((z for z, (a, bb) in zip(d["zeilen"], zip(grenzen, grenzen[1:])) if a <= s < bb), d["zeilen"][-1])
        saetze.append(satz)
        i_satz = d["zeilen"].index(satz)
        prompts.append(regie_bild[i_satz].get("ki", "") if i_satz < len(regie_bild) else "")
    meta = {"r": r, "roh": [b for b, _, _, _ in roh], "woerter": props_woerter, "koord": koord,
            "schnitte": schnitte, "saetze": saetze, "prompts": prompts,
            "echt": {str(p) for p in plan_flat(plan) if "_ki" not in pathlib.Path(p).name}}
    return meta


def brauchbar(pfad):
    """Leere Seiten, Blaupausen und flache Scans aussortieren (zu wenig Kontrast/Struktur)."""
    try:
        from PIL import Image, ImageFilter
        im = Image.open(pfad).convert("L").resize((96, 96))
        px = np.asarray(im, dtype=float)
        kanten = np.asarray(im.filter(ImageFilter.FIND_EDGES), dtype=float).mean()
        ok = px.std() >= 30 and kanten >= 9 and not (px.mean() > 215 and px.std() < 50 and kanten < 25)
        if not ok:
            print(f"  Bild aussortiert (flach/leer): {pathlib.Path(pfad).name} std={px.std():.0f} kanten={kanten:.0f}")
        return ok
    except Exception:  # auch DecompressionBomb: Bild verwerfen statt Slot abbrechen
        return False


def archiv_sperre(meta, grenzen, minimum):
    """Im Schnitt müssen eigene echte Archivdateien nach dem Cover sichtbar bleiben."""
    import kritiker_check

    cover_ende = min(2.0, grenzen[1]) if len(grenzen) > 2 else 1.8
    cta_start = grenzen[-2]
    sichtbar = {str(pfad) for pfad, s, e in meta["schnitte"]
                if str(pfad) in meta["echt"] and min(e, cta_start) > max(s, cover_ende)}
    if len(sichtbar) < minimum:
        raise kritiker_check.HarteSperre(f"nur {len(sichtbar)} verschiedene echte Archivbilder im Schnitt (mind. {minimum})")


def plan_flat(plan):
    return [p for bl in plan for p in bl]


VARIANTEN = ["voll", "polaroid", "voll", "lupe", "film", "voll", "split"]
UEBERGAENGE = ["zoom", "whip", "flash", "drop", "glitch"]


def cta_schluss(b, s, e, max_s=3.0):
    """Schluss-CTA ueber die ganze letzte Zeile: Stuecke <= max_s, abwechselnd 'COMMENT WORT' und 'WORT' (sichtbarer Wechsel,
    immer das Keyword im Bild, harte Sperre 'nichts > 4 s')."""
    import math
    n = max(1, math.ceil((e - s) / max_s))
    return [({"art": "wort", "cta": True, "worte": b["worte"] if k % 2 == 0 else b["worte"][-1:]}, None,
             s + (e - s) * k / n, s + (e - s) * (k + 1) / n) for k in range(n)]


def gestalten(roh, pool):
    """Kein Bild-Look und kein Uebergang zweimal hintereinander (Nico 07.12.: 'mehr Variation')."""
    import random
    vi, letzte_v, vorher_bild = random.randrange(len(VARIANTEN)), None, None   # jedes Video anders, auch der 2. Schnitt
    t0 = random.randrange(len(UEBERGAENGE))
    for k, (b, pfad, s, e) in enumerate(roh):
        b["trans"] = UEBERGAENGE[(k + t0) % len(UEBERGAENGE)]
        if k == 0 and b["trans"] in ("flash", "glitch"):   # 12.12.: Blitz ab Bild 0 ueberstrahlte den Hook in Frame 0
            b["trans"] = "zoom"
        if b.get("art") == "foto" and pfad:
            v = "voll"
            for _ in range(len(VARIANTEN)):
                v = VARIANTEN[vi % len(VARIANTEN)]; vi += 1
                if v == letzte_v or (v == "split" and len(pool) < 2) or (v == "lupe" and e - s < 1.8):
                    continue
                break
            if b.get("loop"):
                v = "voll"
            b["variante"], letzte_v = v, v
            if v == "split":
                andere = [p for p in pool if p != str(pfad)]
                b["_bild2"] = andere[(k * 3) % len(andere)] if andere else None
            elif v == "polaroid":
                b["_bild2"] = vorher_bild
            vorher_bild = str(pfad)


def _masse(pfad):
    try:
        from PIL import Image
        with Image.open(pfad) as bild:
            return bild.size
    except Exception:
        return (0, 0)


def render(ordner, meta, schnitte, dauer, musik, wahl=None, zeilen=None, grenzen=None):
    import datetime
    job = re.sub(r"[^a-z0-9-]", "", ordner.name.lower())[:60]
    ziel = STUDIO / "public" / "jobs" / job
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    shutil.copy(ordner / "voice.mp3", ziel / "voice.mp3")
    r, koord = meta["r"], meta["koord"]
    S = "sfx_el/echoes/"
    sfx, shakes, beats, kopiert = [], [], [], {}

    def ton(t, name, v):
        if wahl:   # S3: Klang-Signatur je Look
            import looks
            f = looks.ton_pfad(name, S, wahl["look"], "geschichte")
            if f:
                sfx.append({"t": round(max(0.0, t), 3), "f": f, "v": v})
        elif (STUDIO / "public" / S / f"{name}.mp3").exists():
            sfx.append({"t": round(max(0.0, t), 3), "f": S + name + ".mp3", "v": v})

    def kopie(pfad):
        pfad = str(pfad)
        if pfad not in kopiert:
            name = f"b{len(kopiert):02d}{pathlib.Path(pfad).suffix}"
            shutil.copy(pfad, ziel / name)
            kopiert[pfad] = f"jobs/{job}/{name}"
        return kopiert[pfad]

    echt = meta["echt"]
    held = next((p for p, _, _ in schnitte if p and str(p) in echt), None) or next((p for p, _, _ in schnitte if p), None)
    ton(0.0, "boom", 0.6); shakes.append(0.04)
    foto_n = 0
    for (pfad, s, e), b in zip(schnitte, meta["roh"]):
        art = b.get("art", "foto")
        if art == "cta":
            continue
        beat = {"s": round(s, 3), "e": round(e, 3), "art": art, "trans": b.get("trans", "zoom")}
        for f in ("titel", "unter", "stempel", "zahl", "zahlKlein", "zitat", "quelle", "worte", "variante"):
            if b.get(f):
                beat[f] = b[f]
        if art == "karte" and koord:
            beat.update(lat=koord[0], lon=koord[1], ort=r.get("ort", ""))
        if pfad:
            beat["bild"] = kopie(pfad); beat["echt"] = str(pfad) in echt
            beat["bw"], beat["bh"] = _masse(pfad)
            if b.get("_bild2"):
                beat["bild2"] = kopie(b["_bild2"]); beat["echt2"] = str(b["_bild2"]) in echt
        elif art == "foto":
            beat["art"] = "titel"; beat["titel"] = beat.get("titel") or r.get("hook", "")[:30]
        beats.append(beat)
        art, d, sichtbar = beat["art"], e - s, s >= 1.9
        if not sichtbar:
            continue
        # Toene nur auf sichtbare Ereignisse (LESSONS #68), wenige und gezielt
        if art == "wort":
            for i in range(len(beat.get("worte", []))):
                ton(s + i * 0.22, "boom" if i == 0 else "hit", 0.55 if i == 0 else 0.42); shakes.append(s + i * 0.22)
        elif art == "titel":
            ton(s, "whoosh", 0.35); ton(s + 0.45, "hit", 0.5); shakes.append(s + 0.45)
        elif art == "zahl":
            ton(s, "typewriter", 0.3); ton(s + 0.86, "hit", 0.5); shakes.append(s + 0.86)
        elif art == "karte":
            ton(s, "whoosh", 0.35); ton(s + min(d, 1.8), "stamp", 0.55); shakes.append(s + min(d, 1.8))
        elif art == "zitat":
            ton(s + 0.12, "typewriter", 0.4)
        else:
            foto_n += 1
            v = beat.get("variante")
            if v == "polaroid":
                ton(s, "paper", 0.45)
            elif v == "lupe":
                ton(s + 0.15, "reveal", 0.4)
            elif v == "film":
                ton(s, "film", 0.35)
            elif beat["trans"] == "flash":
                ton(s, "shutter", 0.45)
            elif foto_n % 2 == 0:
                ton(s, "whip" if beat["trans"] == "whip" else "whoosh", 0.32)
            if beat.get("titel"):
                ton(s + 0.12, "hit", 0.35)
        if beat.get("stempel"):
            ton(max(s, 1.95) + 0.3, "stamp", 0.6); shakes.append(max(s, 1.95) + 0.3)
    cta = r.get("cta") or None
    if cta and all(cta.get(k) for k in ("frage", "a", "b")):
        letzte_s = [s for (_, s, _), b in zip(schnitte, meta["roh"]) if b.get("art") == "cta"]
        cs = letzte_s[0] if letzte_s else max(0, dauer - 4)
        letzte_zeile = meta["saetze"][-1] if meta.get("saetze") else ""
        if "?" not in letzte_zeile:
            cs = max(cs, dauer - 3.4)     # Abstimmung erst zur Frage, nicht waehrend der letzten Fakten
        cs = round(cs, 3)
        cta = {"s": cs, "frage": cta["frage"], "a": cta["a"], "b": cta["b"]}
        ton(cs - 2.0, "riser", 0.4); ton(cs, "boom", 0.6); shakes.append(cs)
    else:
        cta = None
    musik_el = sorted((STUDIO / "public" / "musik_el").glob("echoes_*.mp3"))
    musik_pfad = f"musik_el/{musik_el[datetime.date.today().toordinal() % len(musik_el)].name}" if musik_el else None
    props = {"audio": f"jobs/{job}/voice.mp3", "musik": musik_pfad, "dauer": round(dauer, 2), "woerter": meta["woerter"],
             "beats": beats, "hook": r.get("hook") or " ".join(str((meta.get("saetze") or [""])[0]).split()[:6]), "held": kopie(held) if held else None, "jahr": r.get("jahr"),
             "ort": r.get("ort", ""), "fall": str(r.get("fall") or "").upper()[:30], "cta": cta, "sfx": sfx,
             "shakes": sorted(set(round(x, 3) for x in shakes)), "sprache": meta.get("sprache", "en")}
    komp = "Echoes2"
    if wahl:   # S3: Look-Komposition (60 fps), Cover = Frame 0 mit gesprochenem Hook, Keyword-CTA statt A/B-Karte
        import kritiker_check, looks
        zeilen = zeilen or meta.get("saetze") or [""]
        komp = wahl["komposition"]
        props["look"] = wahl["look"]
        if wahl.get("musik"):
            props["musik"] = wahl["musik"]
        else:   # Review: Pool leer -> tatsaechlich genutzte Datei ins Gedaechtnis
            wahl["musik"] = props["musik"]
        ende = round(min(2.0, grenzen[1]) if grenzen and len(grenzen) > 2 else 1.8, 3)
        props["cover"] = {"layout": wahl["cover"], "e": ende, "hook": str(zeilen[0])}
        wort = kritiker_check.cta_wort(zeilen[-1])
        if wort:
            props["kw"] = {"s": round(grenzen[-2] if grenzen and len(grenzen) > 2 else max(0, dauer - 3.4), 3), "wort": wort,
                           "label": looks.texte(meta.get("sprache", "en"))["kommentiere"]}
            props["cta"] = None
    (ordner / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    cmd = [npx, "remotion", "render", "src/index.ts", komp, str((ordner / "video.mp4").resolve()),
           f"--props={(ordner / 'props.json').resolve()}", "--log=error", "--concurrency=50%", "--crf=20"]
    p = subprocess.run(cmd, cwd=STUDIO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    shutil.rmtree(ziel, ignore_errors=True)
    if p.returncode:
        raise RuntimeError("Remotion: " + (p.stderr or p.stdout)[-800:])
    if wahl:
        import looks
        vor, nach, tp = looks.lautheit_normalisieren(ordner / "video.mp4")
        if vor is not None:
            print(f"  Lautheit: {vor:.1f} -> {nach:.1f} LUFS, True Peak {tp:.1f} dBTP")
    print(f"  Remotion {komp}: {len(beats)} Beats, {len(sfx)} Toene, Musik {props['musik']}")
