"""Medien-Werkzeuge fuer das Team: Wikipedia (Quelle), Wikimedia Commons (echte, freie Bilder),
eigene Hintergrundmusik (selbst erzeugt, keine Lizenzfragen) und der Render v3."""
import json, re, subprocess, urllib.request, urllib.error, urllib.parse, pathlib, time, wave
import numpy as np

UA = {"User-Agent": "auto-shorts/1.1 (https://github.com/NicoOrtmann/geschaeftsfuehrer; educational TikTok shorts) python-urllib"}
UNBRAUCHBAR = re.compile(r"plan|drawing|blueprint|elevation|profile|sheet|deck|diagram|signature|logo|coat.of.arms|flag|seal|icon|[.]svg|[.]pdf|page [0-9]|p[.] ?[0-9]", re.I)
FREI = re.compile(r"(?:public domain(?: mark(?: 1\.0)?)?|pd|cc[ -]?(?:zero|0)(?: 1\.0(?: universal)?)?|no restrictions)", re.I)
NENNUNG = re.compile(r"^cc[ -]by(-sa)?( \d\.\d)?$", re.I)   # erlaubt mit Urhebernennung (kein NC/ND)


AUSFAELLE = [0]   # gescheiterte Wikimedia-Abfragen. None oder [] allein sagt nicht, ob es nichts gibt oder nichts ankam.


def _lizenz(meta):
    """'frei' (gemeinfrei/CC0), 'nennung' (CC BY/BY-SA -> Urheber in die Caption) oder None."""
    l = re.sub("<.*?>", "", meta.get("LicenseShortName", {}).get("value", "")).strip()
    if FREI.fullmatch(l):
        return "frei", l
    if NENNUNG.match(l):
        return "nennung", l
    return None, l


def _jahr(meta):
    """S2 (Nico 12.12.): Aufnahme-/Entstehungsjahr aus den Commons-Metadaten (DateTimeOriginal), sonst None (undatiert)."""
    d = re.sub("<.*?>", " ", meta.get("DateTimeOriginal", {}).get("value", ""))
    m = re.search(r"(?<!\d)(1[0-9]{3}|20[0-9]{2})(?!\d)", d)
    return int(m.group(1)) if m else None


def _autor(meta):
    a = re.sub("<.*?>", "", meta.get("Artist", {}).get("value", "")).strip()
    return re.sub(r"\s+", " ", a)[:40] or "unknown"


def _get(url, timeout=40):
    """Mit Pause + Wiederholung bei 429 (Wikimedia drosselt schnelle Folgeanfragen)."""
    for v in range(4):
        try:
            time.sleep(1.2)
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout))
        except urllib.error.HTTPError as e:
            if e.code != 429 or v == 3:
                raise
            time.sleep(15 * (v + 1))


def wikipedia(thema, zeichen=7000):
    """Echte Quelle zum Thema: bester Wikipedia-Artikel, Klartext. Liefert (titel, text, url) oder None."""
    try:
        q = urllib.parse.urlencode({"action": "query", "format": "json", "list": "search", "srsearch": thema, "srlimit": 8})
        treffer = [x["title"] for x in _get("https://en.wikipedia.org/w/api.php?" + q)["query"]["search"]]
        kurz = re.sub(r"^(the )", "", thema.strip(), flags=re.I)
        kurz = re.sub(r"\s+(heist|mystery|incident|event|case)$", "", kurz, flags=re.I)
        for s in dict.fromkeys([re.sub(r"^(the )", "", thema.strip(), flags=re.I), kurz]):
            q2 = urllib.parse.urlencode({"action": "opensearch", "format": "json", "search": s, "limit": 5,
                                         "redirects": "resolve", "namespace": 0})
            try:
                treffer = _get("https://en.wikipedia.org/w/api.php?" + q2)[1] + treffer
            except Exception:
                AUSFAELLE[0] += 1   # Suche läuft weiter, ein leeres Ergebnis ist dann aber kein Befund
        treffer = list(dict.fromkeys(treffer))
        schlecht = ("in popular culture", "list of", "disambiguation", "in fiction", "(film)", "(novel)", "(song)", "(album)")
        gut = [x for x in treffer if not any(s in x.lower() for s in schlecht)]
        if not gut:
            return None
        stop = {"the", "a", "an", "of", "and", "in", "on"}
        tok = lambda s: {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in stop}
        ziel = tok(thema)
        punkte = lambda x: len(tok(x) & ziel) - 0.4 * len(tok(x) - ziel) - 0.01 * gut.index(x)
        titel = max(gut, key=punkte)
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "extracts", "explaintext": 1,
                                    "titles": titel, "redirects": 1})   # exchars ist bei ganzen Seiten auf 1200 gedeckelt
        seite = next(iter(_get("https://en.wikipedia.org/w/api.php?" + q)["query"]["pages"].values()))
        return titel, seite.get("extract", "")[:zeichen], "https://en.wikipedia.org/wiki/" + urllib.parse.quote(titel.replace(" ", "_"))
    except Exception as e:
        AUSFAELLE[0] += 1
        print(f"  Wikipedia-Fehler: {e}")
        return None


_COMMONS_PAUSE_BIS = 0.0


def _commons_dateien(seiten):
    out = []
    for p in seiten.values():
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        art, lizenz = _lizenz(meta)
        if not art or UNBRAUCHBAR.search(p.get("title", "")):
            continue
        if ii.get("width", 0) < 500:
            continue
        beschr = re.sub("<.*?>", "", meta.get("ImageDescription", {}).get("value", ""))[:200]
        out.append({"titel": p["title"], "beschreibung": beschr, "url": ii.get("thumburl") or ii.get("url"), "lizenz": lizenz,
                    "dateiseite": ii.get("descriptionurl"), "sha1": ii.get("sha1"),
                    "art": art, "autor": _autor(meta), "jahr": _jahr(meta)})
    return out


def commons(suche, n=8):
    """Freie Bilder von Commons. Ein API-Fehler zählt nicht als leere Trefferliste."""
    global _COMMONS_PAUSE_BIS
    if time.monotonic() < _COMMONS_PAUSE_BIS:
        AUSFAELLE[0] += 1
        return []
    try:
        q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
                                    "gsrsearch": suche + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": n,
                                    "prop": "imageinfo", "iiprop": "url|size|sha1|extmetadata", "iiurlwidth": 1280})
        antwort = _get("https://commons.wikimedia.org/w/api.php?" + q)
        if "error" in antwort:
            AUSFAELLE[0] += 1
            code = antwort["error"].get("code", "unbekannt")
            print(f"  Commons-Suche ausgefallen ({code})")
            if code == "cirrussearch-too-busy-error":
                _COMMONS_PAUSE_BIS = time.monotonic() + 120
            return []
        return _commons_dateien(antwort.get("query", {}).get("pages", {}))
    except Exception as e:
        AUSFAELLE[0] += 1
        print(f"  Commons-Fehler ({suche}): {e}")
        return []


def commons_kategorie(titel, n=24):
    """Direkte Dateimitglieder einer Ereigniskategorie auch bei Ausfall der Volltextsuche."""
    try:
        q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "categorymembers",
                                    "gcmtitle": f"Category:{titel}", "gcmtype": "file", "gcmlimit": n,
                                    "prop": "imageinfo", "iiprop": "url|size|sha1|extmetadata", "iiurlwidth": 1280})
        antwort = _get("https://commons.wikimedia.org/w/api.php?" + q)
        AUSFAELLE[0] += "error" in antwort
        return _commons_dateien(antwort.get("query", {}).get("pages", {}))
    except Exception as e:
        AUSFAELLE[0] += 1
        print(f"  Commons-Kategoriefehler ({titel}): {e}")
        return []


def commons_suche_ausgefallen():
    return time.monotonic() < _COMMONS_PAUSE_BIS


def artikel_bilder(titel, n=40):
    """Alle freien Bilder, die im Wikipedia-Artikel selbst stecken (meist die echten Archivfotos)."""
    if not titel:
        return []
    try:
        q = urllib.parse.urlencode({"action": "query", "format": "json", "titles": titel, "redirects": 1,
                                    "generator": "images", "gimlimit": n, "prop": "imageinfo",
                                    "iiprop": "url|size|sha1|extmetadata", "iiurlwidth": 1280})
        antwort = _get("https://en.wikipedia.org/w/api.php?" + q)
        AUSFAELLE[0] += "error" in antwort
        seiten = antwort.get("query", {}).get("pages", {})
    except Exception as e:
        AUSFAELLE[0] += 1
        print(f"  Artikelbilder-Fehler ({titel}): {e}")
        return []
    out = []
    for p in seiten.values():
        ii = (p.get("imageinfo") or [{}])[0]
        if not re.search(r"\.(jpe?g|png|tiff?)$", p.get("title", ""), re.I) or ii.get("width", 0) < 400:
            continue
        meta = ii.get("extmetadata", {})
        art, lizenz = _lizenz(meta)
        if not art or UNBRAUCHBAR.search(p.get("title", "")):
            continue
        beschr = re.sub("<.*?>", "", meta.get("ImageDescription", {}).get("value", ""))[:200]
        out.append({"titel": p["title"], "beschreibung": beschr, "url": ii.get("thumburl") or ii.get("url"), "lizenz": lizenz,
                    "dateiseite": ii.get("descriptionurl"), "sha1": ii.get("sha1"),
                    "art": art, "autor": _autor(meta), "jahr": _jahr(meta)})
    return out


_LETZTER = [0.0]


def laden(url, ziel):
    for v in range(4):
        warte = 1.5 - (time.time() - _LETZTER[0])      # hoeflich: max. ~1 Download pro 1,5 s (Wikimedia drosselt sonst mit 429)
        if warte > 0:
            time.sleep(warte)
        try:
            _LETZTER[0] = time.time()
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
            if len(data) > 15000:
                pathlib.Path(ziel).write_bytes(data)
                return True
        except Exception as e:
            print(f"  Download {v+1}: {e}")
            if "429" in str(e) or "Too many" in str(e):
                time.sleep(15 * (v + 1))
                continue
        time.sleep(4 * (v + 1))
    return False


# ---------------------------------------------------------------- Musik (selbst erzeugt)
def musik(stil, ziel, dauer=75, seed=1):
    """Dunkler Ambient-Teppich (geschichte) oder ruhiger Synth-Puls (tech). Selbst erzeugt -> keine Lizenzfragen."""
    ziel = pathlib.Path(ziel)
    ziel.parent.mkdir(parents=True, exist_ok=True)
    if ziel.exists():
        return ziel
    SR = 44100
    t = np.arange(int(SR * dauer)) / SR
    rng = np.random.default_rng(seed)
    f = lambda m: 440.0 * 2 ** ((m - 69) / 12)
    out = np.zeros_like(t)
    if stil == "geschichte":
        akkorde = [[38, 45, 50, 53], [34, 41, 46, 50], [36, 43, 48, 51], [33, 40, 45, 48]]  # Dm Bb Cm Am, tief
        seg = dauer / len(akkorde) / 2
        for k in range(int(dauer / seg)):
            a = akkorde[k % len(akkorde)]
            s, e = int(k * seg * SR), int(min((k + 1) * seg + 2.5, dauer) * SR)
            tt = t[s:e] - t[s]
            env = np.minimum(1, tt / 2.5) * np.minimum(1, (tt[-1] - tt + 1e-9) / 2.5)
            for m in a:
                for det in (-0.6, 0.6):
                    out[s:e] += 0.05 * env * np.sin(2 * np.pi * f(m) * (1 + det / 1000) * tt)
        out += 0.12 * np.sin(2 * np.pi * f(26) * t) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9))   # Bass-Drone
        puls = (np.sin(2 * np.pi * t * (64 / 60)) > 0.995).astype(float)                       # Herzschlag 64 bpm
        out += 0.25 * np.convolve(puls, np.exp(-np.arange(2000) / 300) * np.sin(np.arange(2000) * 0.012), "same")
    else:
        akkorde = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
        beat = 60 / 96
        for k in range(int(dauer / beat)):
            a = akkorde[(k // 8) % 4]
            s, e = int(k * beat * SR), int(min(k * beat + beat * 0.9, dauer) * SR)
            tt = t[s:e] - t[s]
            env = np.exp(-tt * 3)
            for m in a:
                out[s:e] += 0.06 * env * np.sign(np.sin(2 * np.pi * f(m) * tt)) * 0.5
            out[s:e] += 0.08 * np.exp(-tt * 18) * np.sin(2 * np.pi * f(36) * tt)
    out += 0.004 * rng.standard_normal(len(t))
    out = out / (np.abs(out).max() + 1e-9) * 0.8
    roh = ziel.with_suffix(".roh.wav")
    with wave.open(str(roh), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(roh), "-af",
                    "lowpass=f=2200,aecho=0.8:0.7:120|260:0.25|0.15,afade=t=in:d=2", str(ziel)], check=True)
    roh.unlink()
    return ziel


# ---------------------------------------------------------------- Render v3
def render_v3(ordner, schnitte, dauer, musik_datei):
    """schnitte = [(bildpfad, start, ende)]. Jedes Bild: unscharfer Hintergrund + scharfes Bild mittig,
    langsamer Zoom (abwechselnd rein/raus), Schnitt alle ~2-3 s, Fortschrittsbalken, Untertitel,
    Musik unter der Stimme (duckt automatisch, wenn gesprochen wird)."""
    args, filt = ["ffmpeg", "-y", "-loglevel", "error"], []
    for i, (b, s, e) in enumerate(schnitte):
        F = max(int(round((e - s) * 30)), 8)
        if str(b).endswith(".mp4"):
            args += ["-stream_loop", "-1", "-t", f"{e - s + 0.2:.3f}", "-i", str(b)]
            filt.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,"
                        f"trim=duration={e - s:.3f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}]")
            continue
        args += ["-i", str(b)]
        z = f"1+0.12*on/{F}" if i % 2 == 0 else f"1.12-0.12*on/{F}"
        filt.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,split[a{i}][b{i}];"
            f"[a{i}]boxblur=28:2,eq=brightness=-0.18:saturation=0.8[bg{i}];"
            f"[b{i}]scale=1080:1920:force_original_aspect_ratio=decrease[fg{i}];"
            f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,scale=2160:3840,"
            f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={F}:s=1080x1920:fps=30,"
            f"setsar=1,format=yuv420p[v{i}]")
    n = len(schnitte)
    filt.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
    import os
    ass_filter = f"ass=sub.ass:fontsdir={os.environ['FONTS_DIR']}" if os.environ.get("FONTS_DIR") else "ass=sub.ass"
    filt.append(f"[cat]drawbox=x=0:y=0:w=iw:h=ih:color=black@0.22:t=fill,"
                f"drawbox=x=0:y=ih-14:w='iw*t/{dauer:.2f}':h=14:color=0xE6B441@0.9:t=fill,"
                + ass_filter + ",format=yuv420p[out]")
    args += ["-i", "voice.mp3", "-stream_loop", "-1", "-i", str(musik_datei)]
    filt.append(f"[{n+1}:a]volume=0.22,atrim=0:{dauer:.2f}[m];[{n}:a]asplit[v1][v2];"
                f"[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];"
                f"[v1][md]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={dauer-1.2:.2f}:d=1.2,"
                f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]")
    args += ["-filter_complex", ";".join(filt), "-map", "[out]", "-map", "[aout]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k",
             "-t", f"{dauer:.2f}", "video.mp4"]
    r = subprocess.run(args, cwd=ordner, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError("ffmpeg v3: " + r.stderr[-600:])


# ---------------------------------------------------------------- Pexels (echte Videoclips, kostenlos, kommerziell nutzbar)
def pexels_clip(suche, ziel, min_dauer=3):
    from auto import env_key
    key = env_key("PEXELS_API_KEY")
    if not key:
        return False
    try:
        q = urllib.parse.urlencode({"query": suche, "orientation": "portrait", "per_page": 6, "size": "medium"})
        r = urllib.request.Request("https://api.pexels.com/videos/search?" + q, headers={"Authorization": key, **UA})
        videos = json.load(urllib.request.urlopen(r, timeout=30)).get("videos", [])
    except Exception as e:
        print(f"  Pexels-Fehler ({suche}): {e}")
        return False
    for v in videos:
        if v.get("duration", 0) < min_dauer:
            continue
        dateien = [f for f in v.get("video_files", []) if f.get("height") and f.get("width")
                   and f["height"] >= f["width"] and 1000 <= f["height"] <= 2000]
        if not dateien:
            continue
        f = min(dateien, key=lambda f: abs(f["height"] - 1920))
        if laden(f["link"], ziel):
            return True
    return False


# ---------------------------------------------------------------- Pixabay (Ersatz fuer Pexels, gratis Key)
def pixabay_clip(suche, ziel, min_dauer=3):
    from auto import env_key
    key = env_key("PIXABAY_API_KEY")
    if not key:
        return False
    try:
        q = urllib.parse.urlencode({"key": key, "q": suche[:95], "per_page": 8, "safesearch": "true", "video_type": "film"})
        hits = json.load(urllib.request.urlopen(urllib.request.Request("https://pixabay.com/api/videos/?" + q, headers=UA),
                                                timeout=30)).get("hits", [])
    except Exception as e:
        print(f"  Pixabay-Fehler ({suche}): {e}")
        return False
    for h in hits:
        if h.get("duration", 0) < min_dauer:
            continue
        v = h.get("videos", {})
        for groesse in ("large", "medium"):
            f = v.get(groesse) or {}
            if f.get("url") and f.get("height", 0) >= 720:
                if laden(f["url"], ziel):
                    return True
    return False


def clip(suche, ziel):
    """Erst Pixabay (Key vorhanden?), dann Pexels (falls je ein Key kommt)."""
    return pixabay_clip(suche, ziel) or pexels_clip(suche, ziel)
