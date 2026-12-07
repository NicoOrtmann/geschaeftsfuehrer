"""Remotion-Abteilung: FreeLLM schreibt den Regieplan (Beat pro Satz), Python prueft ihn gegen die Fakten
und rendert ihn mit der Vorlage studio/src/Echoes.tsx."""
import json, os, pathlib, re, shutil, subprocess, urllib.parse, wave
import numpy as np
import auto, gehirn, medien

STUDIO = pathlib.Path(__file__).parent.parent / "studio"
STEMPEL = ["UNSOLVED", "TRUE STORY", "LEGEND", "DEBUNKED", "CLASSIFIED", "CONFIRMED", "MYSTERY"]
STARK = "gpt-oss-120b"


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower())


def regie(d, quelle, cfg, nische):
    prompt = (
        "You are the director of a TikTok history channel with a vintage case-file look (old newspaper headlines, archive photos, "
        "rubber stamps, an old map). For EACH spoken line choose ONE visual beat:\n"
        "- foto: an archive photo or reconstruction fills the screen (optional 'titel' = newspaper headline over it, max 4 words)\n"
        "- titel: a big newspaper headline (max 4 words) + optional 'unter' (max 5 words)\n"
        "- zahl: a big number that counts up; ONLY a number that literally appears in that line ('zahl' like '400' or '6 DAYS', "
        "'zahlKlein' = what it counts, max 4 words)\n"
        "- karte: an old map zooming onto the place (use at most once, early)\n"
        "- zitat: ONLY a quote copied word-for-word from the source text, with 'quelle' = who said/wrote it\n"
        f"Optional 'stempel' on at most 2 lines, from: {STEMPEL}. Vary the beats: never 3 x the same type in a row, at least half fotos.\n"
        "For every line give 'hl': 1-2 key words copied exactly from that line (they get highlighted).\n"
        "Also: 'hook' (max 6 words, shown big in the opening second), 'jahr' (year of the event as integer, or null), "
        "'ort' (place, max 3 words), 'fall' (case label, max 3 words, e.g. 'STRASBOURG 1518'), "
        "'cta' = {'frage': short question viewers argue about (max 6 words), 'a': answer A (max 6 words), 'b': answer B (max 6 words)}.\n\n"
        f"{quelle[:3500]}\n\nLINES:\n" + "\n".join(f"{i}. {z}" for i, z in enumerate(d["zeilen"])) +
        '\n\nReturn ONLY JSON: {"hook": "", "jahr": 0, "ort": "", "fall": "", "cta": {"frage": "", "a": "", "b": ""}, '
        '"beats": [{"art": "foto", "titel": "", "unter": "", "stempel": "", "zahl": "", "zahlKlein": "", "zitat": "", "quelle": "", "hl": []}]}')
    r = gehirn._json(auto.llm(prompt, system=gehirn.system_prompt(nische, cfg), model=STARK), key="beats")
    beats = r.get("beats") or []
    while len(beats) < len(d["zeilen"]):
        beats.append({"art": "foto"})
    return r, beats[:len(d["zeilen"])]


def pruefen(r, beats, d, quelle_text, koord):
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
        if art not in ("foto", "titel", "zahl", "karte", "zitat"):
            art = "foto"
        if len(vorher) >= 2 and vorher[-1] == vorher[-2] == art and art != "foto":
            art = "foto"
        b["art"] = art
        st = str(b.get("stempel") or "").upper().strip()
        b["stempel"] = st if st in STEMPEL and n_stempel < 2 else ""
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


def vorbereiten(d, woerter, grenzen, plan, regie_bild, cfg, nische, url, quelle, thema):
    """Erstellt den Beat-Plan. Liefert meta mit schnitte (bild|None, s, e), saetze, prompts, props-Grundlage."""
    koord = koordinaten(url) if url else None
    r, beats = regie(d, quelle, cfg, nische)
    beats = pruefen(r, beats, d, quelle, koord)
    hl_woerter = {_norm(h) for b in beats for h in (b.get("hl") or []) if isinstance(h, str)}
    props_woerter = [{"s": round(s, 3), "e": round(e, 3), "t": w, "hl": _norm(w) in hl_woerter} for s, e, w in woerter]
    schnitte, saetze, prompts, roh = [], [], [], []
    MAX = 2.8
    pool = [p for p in dict.fromkeys(str(x) for x in plan_flat(plan) if str(x).endswith(".jpg")) if brauchbar(p)]
    zeiger = [0]
    def naechstes(bevorzugt, zuletzt):
        for p in bevorzugt:
            if p in pool and p != zuletzt and p not in benutzt_hier:
                return p
        for _ in range(len(pool)):
            p = pool[zeiger[0] % len(pool)]; zeiger[0] += 1
            if p != zuletzt:
                return p
        return pool[0] if pool else None
    zuletzt = None
    for i, b in enumerate(beats):
        s, e = grenzen[i], grenzen[i + 1]
        eigene = [str(p) for p in plan[i] if str(p).endswith(".jpg")]
        benutzt_hier = set()
        if i == len(beats) - 1 and r.get("cta"):
            roh.append(({"art": "cta"}, None, s, e)); continue
        t0 = s
        if b["art"] != "foto":
            g_e = min(e, s + 2.4) if e - s > 3.0 else e
            roh.append((b, None, s, g_e)); t0 = g_e
        n = max(1, round((e - t0) / MAX + 0.49)) if e - t0 > 0.3 else 0
        for k in range(n):
            a_, e_ = t0 + (e - t0) * k / n, t0 + (e - t0) * (k + 1) / n
            p = naechstes(eigene, zuletzt)
            if not p:
                roh.append(({"art": "titel", "titel": b.get("titel") or r.get("hook", "")[:30]}, None, a_, e_)); continue
            benutzt_hier.add(p); zuletzt = p
            erste = k == 0 and b["art"] == "foto"
            roh.append(({**b, "art": "foto"} if erste else {"art": "foto", "titel": b.get("titel", "") if b["art"] == "foto" else ""},
                        p, a_, e_))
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
    except Exception:
        return True


def plan_flat(plan):
    return [p for bl in plan for p in bl]


def render(ordner, meta, schnitte, dauer, musik):
    sfx_dateien()
    job = re.sub(r"[^a-z0-9-]", "", ordner.name.lower())[:60]
    ziel = STUDIO / "public" / "jobs" / job
    if ziel.exists():
        shutil.rmtree(ziel)
    ziel.mkdir(parents=True)
    shutil.copy(ordner / "voice.mp3", ziel / "voice.mp3")
    if musik and pathlib.Path(musik).exists():
        shutil.copy(musik, ziel / "musik.wav")
    r, koord = meta["r"], meta["koord"]
    beats, sfx = [], []
    for k, ((pfad, s, e), b) in enumerate(zip(schnitte, meta["roh"])):
        beat = {"s": round(s, 3), "e": round(e, 3), "art": b.get("art", "foto")}
        if beat["art"] == "cta":
            continue
        for f in ("titel", "unter", "stempel", "zahl", "zahlKlein", "zitat", "quelle"):
            if b.get(f):
                beat[f] = b[f]
        if beat["art"] == "karte" and koord:
            beat.update(lat=koord[0], lon=koord[1], ort=r.get("ort", ""))
        if pfad:
            name = f"b{k:02d}{pathlib.Path(pfad).suffix}"
            shutil.copy(pfad, ziel / name)
            beat.update(bild=f"jobs/{job}/{name}", echt=str(pfad) in meta["echt"],
                        quelle=("Wikimedia Commons" if str(pfad) in meta["echt"] else beat.get("quelle", "")))
        elif beat["art"] == "foto":
            beat["art"] = "titel"; beat["titel"] = beat.get("titel") or r.get("hook", "")[:30]
        beats.append(beat)
        sfx.append({"t": round(s, 3), "art": "woosh"})
        if beat.get("stempel"):
            sfx.append({"t": round(s + 0.25, 3), "art": "stempel"})
    cta = r.get("cta") or None
    if cta and all(cta.get(k) for k in ("frage", "a", "b")):
        letzte_s = [s for (_, s, _), b in zip(schnitte, meta["roh"]) if b.get("art") == "cta"]
        cta = {"s": round(letzte_s[0] if letzte_s else max(0, dauer - 4), 3), "frage": cta["frage"], "a": cta["a"], "b": cta["b"]}
    else:
        cta = None
    props = {"audio": f"jobs/{job}/voice.mp3", "musik": f"jobs/{job}/musik.wav" if (ziel / "musik.wav").exists() else None,
             "dauer": round(dauer, 2), "woerter": meta["woerter"], "beats": beats, "hook": r.get("hook", ""),
             "jahr": r.get("jahr"), "ort": r.get("ort", ""), "fall": str(r.get("fall") or "").upper()[:30], "cta": cta, "sfx": sfx}
    (ordner / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    cmd = [npx, "remotion", "render", "src/index.ts", "Echoes", str((ordner / "video.mp4").resolve()),
           f"--props={(ordner / 'props.json').resolve()}", "--log=error", "--concurrency=50%", "--crf=24"]
    p = subprocess.run(cmd, cwd=STUDIO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    shutil.rmtree(ziel, ignore_errors=True)
    if p.returncode:
        raise RuntimeError("Remotion: " + (p.stderr or p.stdout)[-800:])
    print(f"  Remotion: {len(beats)} Beats gerendert")
