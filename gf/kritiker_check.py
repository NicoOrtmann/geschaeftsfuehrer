"""S1b: Video-Kritiker mit festen Pruefpunkten statt freier 1-10-Note (Nico 12.12.).
10 Punkte, je ja/nein mit Begruendung; die Note ergibt sich aus den Punkten (10 * bestanden / 10) plus paarweiser Vergleich
gegen ein echtes Top-Video des Kanals (besser +1 / gleich 0 / schlechter -1). Herkunft der Punkte: Top-Videos der Kanaele
und SYNTHESE.md 11.12. (Abschnitt 3-5: Schnitt alle 1-3 s, Hook in Frame 0, Kommentar-CTA, Zahl/Kontrast/Neugier-Hooks).
P1-P5 misst Code (ffmpeg/Text), P6-P10 beurteilt ein Bild-Modell, das NICHT am Video mitgeschrieben hat.
Dazu harte Code-Sperren fuers Posten: Frame-0-Hash und Hook-Aehnlichkeit zu den letzten 8 Posts."""
import base64, io, json, pathlib, re, subprocess
import auto, gehirn, kritiker_video

ROOT = pathlib.Path(__file__).parent
ARCHIV = ROOT / "archiv"              # Nico 12.12.: Frame 0 + Raster NUR geposteter Videos im Repo (Kalibrierung ohne Videodatei)
ARCHIV_TAGE = 90                      # Nico 12.12.: Archiv im Repo nur 90 Tage, Kalibrierung nur aus diesem Zeitraum
RASTER_BREITE = 720                   # Nico 12.12.: Raster 720 px breit (8 Kacheln a 90x160)
JPG_QV = 10                           # ffmpeg-Qualitaet (2 = beste); 12.12. an 6 Videos gemessen: 39-79 KB/Video (Ziel <= 80 KB)
REFERENZ = ROOT / "referenz"          # Raster echter Top-Videos je Kanal (eigene, oeffentlich gepostete Videos)
HASH_GRENZE = 16                      # von 256 Bit; gemessen 12.12.: verschiedene echte Videos >= 28 (Try AI) / >= 62 (Echoes) -> Abstand zur Grenze
JACCARD_GRENZE = 0.5

PUNKTE = {
    "P1": "erster Bildwechsel nach hoechstens 1,5 s",
    "P2": "Schnitt-Tempo: im Schnitt alle hoechstens 3 s ein Bildwechsel",
    "P3": "keine stehende Einstellung/Textkarte laenger als 2 s",
    "P4": "Laenge 12-45 s",
    "P5": "Hook und Thema unterscheiden sich von den letzten 8 Posts (Wort-Jaccard < 0,5)",
    "P6": "Frame 0 zeigt ein Hook-Versprechen gross und in unter 1 s lesbar (max. ~8 Woerter)",
    "P7": "Hook ist Zahl/Kontrast, Neugier-Luecke, Warnung oder klare Behauptung - kein Themen-Etikett",
    "P8": "Bilder passen zum gesagten Satz (Untertitel) und zum Thema; kein Zufalls- oder Fehl-Bild",
    "P9": "aller Text vollstaendig lesbar: nichts abgeschnitten, ueberlappend oder zu klein fuers Handy",
    "P10": "am Ende ein Keyword-Kommentar-CTA ('Kommentiere WORT' / 'Comment WORD'), keine A/B-Abstimmung, keine allgemeine Frage",
}


# ------------------------------------------------------------------ Code-Messungen
def _woerter(t):
    return set(re.findall(r"[a-zäöüß0-9]+", str(t or "").lower())) - {"the", "a", "of", "and", "der", "die", "das", "und", "du", "ich", "in", "to", "is"}


def jaccard(a, b):
    a, b = _woerter(a), _woerter(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def messen(video):
    """Dauer, Bildwechsel (Szenenerkennung), laengste stehende Einstellung (freezedetect)."""
    dauer = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                                 capture_output=True, text=True).stdout.strip() or 0)
    lauf = lambda vf: subprocess.run(["ffmpeg", "-v", "info", "-i", str(video), "-an", "-vf", vf, "-f", "null", "-"],
                                     capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    # 12.12. neu geeicht an 9 lokalen Videos gegen die Soll-Szenen aus props.json: 5 Bilder/s + Schwelle 0,08 findet JEDEN
    # Soll-Wechsel (alt: Einzelbild + 0,12 uebersah weiche Uebergaenge auf hellem Grund -> Try AI "erster Wechsel 25,8 s" statt 2,2 s).
    # Treffer < 0,8 s = Hook-Einblendung, Treffer < 0,6 s nach dem vorigen = derselbe Uebergang.
    schnitte = []
    for t in (float(x) for x in re.findall(r"pts_time:([\d.]+)", lauf("fps=5,select='gt(scene,0.08)',showinfo"))):
        if t >= 0.8 and (not schnitte or t - schnitte[-1] > 0.6):
            schnitte.append(t)
    # laengste Einstellung = groesster Abstand zwischen zwei Wechseln, letzter Wechsel bis Ende eingeschlossen (freezedetect
    # taugt dafuer nicht: eingebrannte Untertitel aendern sich staendig)
    punkte_t = schnitte + [dauer]
    laengste = max([b - a for a, b in zip(punkte_t, punkte_t[1:])], default=dauer)
    r = lauf("freezedetect=n=0.003:d=2")
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", r)]
    enden = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", r)] + [dauer] * (len(re.findall(r"freeze_start", r)) - len(re.findall(r"freeze_end", r)))
    stand = max([e - s for s, e in zip(starts, enden)], default=0.0)
    # Hook in den props belegt kein sichtbares Titelbild (LESSONS #15). Ein einfarbiges erstes Bild hat fast keine Streuung.
    import numpy as np
    bild0 = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-frames:v", "1", "-vf", "scale=108:192,format=gray",
                                          "-f", "rawvideo", "-"], capture_output=True).stdout, np.uint8)
    return {"bild0_streuung": round(float(bild0.std()), 1) if bild0.size else 0.0,
            "dauer": round(dauer, 1), "schnitte": len(schnitte), "erster": round(schnitte[0], 2) if schnitte else dauer,
            "abstand": round(dauer / (len(schnitte) + 1), 2), "stand_max": round(stand, 1), "laengste": round(laengste, 1),
            "wechsel": [round(t, 2) for t in schnitte]}


def cta_wort(text):
    """Keyword des Kommentar-CTA ('Kommentiere „PROMPT“', 'Comment WORD') oder None.
    Nico 12.12.: NUR ein echter Keyword-CTA zaehlt; A/B-Abstimmung oder allgemeine Frage nicht."""
    t = str(text or "")
    m = re.search(r"(?i)\b(kommentier\w*|schreib\w*|comment|type)\b(.*)", t)
    if not m:
        return None
    rest = m.group(2)
    if re.search(r"\b[A-ZÄÖÜ]{2,}[\"'“]?\s+(or|oder)\s+[\"'„“]?[A-ZÄÖÜ]{2,}", rest):   # Review 12.12.: "GEL or STONE" = A/B-Abstimmung
        return None
    q = re.search(r"[\"'„“»«]\s*([^\"'„“»«\s]{2,25})\s*[\"'„“»«]", rest)
    if q:
        return q.group(1).strip(".,!?:").upper()
    g = re.search(r"\b([A-ZÄÖÜ][A-ZÄÖÜ0-9]{2,})\b", rest)   # mind. 3 Grossbuchstaben (nicht "KI"/"AI")
    return g.group(1) if g else None


VERSPRECHEN = re.compile(r"(?i)\b(send\w*|schick\w*|zuschick\w*|dm|direct message|teil 2|part 2|part two|"
                         r"bekommst du|you'?ll get|you get)\b")


def cta_verspricht(text):
    """Nico 12.12. (Trockenlauf: 'Comment GEL and I'll send the lab reports' - die gibt es nicht): ein CTA darf nichts
    versprechen, was der Kanal nicht liefert (Datei, Vorlage, DM, Link, Teil 2). Liefert das Versprechen-Wort oder None."""
    m = VERSPRECHEN.search(str(text or ""))
    return m.group(0) if m else None


def cta_ok(text):
    """P10 per Code: Keyword-Kommentar-CTA vorhanden UND ohne Versand-Versprechen."""
    return cta_wort(text) is not None and not cta_verspricht(text)


class HarteSperre(RuntimeError):
    """Video verstoesst gegen eine harte Code-Sperre und wird nach den Umbau-Runden ausgelassen (kein Slot-Fehler)."""


HART = {"erster": 2.0, "laengste": 4.0, "bild0": 8.0}   # bild0: echte Videos vom 20. bis 26.12. liegen bei 31 bis 43 # Nico 12.12.: erster Bildwechsel <= 2,0 s, danach nichts laenger als 4 s


def hook_text(props):
    """Hook-Text in Frame 0 aus den Render-props (nicht per KI geraten): Echoes/klassisch props['hook'], TryStudio Szene 1."""
    if "cover" in props:
        cover = props["cover"]
        return str(cover.get("hook") or "").strip() if isinstance(cover, dict) else ""
    h = props.get("hook")
    if isinstance(h, list):
        h = " ".join(str(x) for x in h)
    if not h and props.get("szenen"):
        z = props["szenen"][0]
        h = (str(z.get("zeile1") or "") + " " + str(z.get("zeile2") or "")).strip() if float(z.get("s", 1)) == 0 else ""
    return str(h or "").strip()


def laenge_pruefen(dauer, cfg):
    """Harte Sperre Laenge schon nach der Stimme (per Bild-Umbau ohnehin nicht behebbar)."""
    lo, hi = (cfg or {}).get("laenge", [12, 45])
    if not lo <= round(dauer, 1) <= hi:
        raise HarteSperre(f"Laenge {round(dauer, 1)} s ausserhalb {lo}-{hi} s")


def _wortzeiten_passend(ist, soll):
    if not isinstance(ist, list) or not ist or len(ist) != len(soll):
        return False
    try:
        # Studio und Echoes runden auf Millisekunden. Text und Reihenfolge müssen übereinstimmen.
        return all(w["t"] == wort and 0 <= w["s"] <= w["e"]
                   and round(w["s"], 3) == round(s, 3) and round(w["e"], 3) == round(e, 3)
                   for w, (s, e, wort) in zip(ist, soll))
    except (TypeError, KeyError, ValueError):
        return False


def sperren_fuer(ordner, script, cfg, *, woerter=None):
    """Fuer umbau_schleife: urteil -> harte Sperren des aktuell gerenderten Videos (Messung aus dem Urteil, props aus dem Ordner)."""
    soll = tuple(woerter or ())
    def f(urteil):
        props = json.loads((ordner / "props.json").read_text(encoding="utf-8")) if (ordner / "props.json").exists() else {}
        sperren = code_sperren(urteil["messung"], props, script, cfg)
        if soll and ("audio" in props or "woerter" in props) and not _wortzeiten_passend(props.get("woerter"), soll):
            sperren.append({"code": "untertitel", "text": "Untertitel weichen von den Wortzeiten der Stimme ab"})
        return sperren
    return f


def code_sperren(messung, props, script, cfg):
    """Nico 12.12.: messbare Pruefpunkte als harte Sperren, unabhaengig vom Noten-Schalter. Liefert [{code, text}], leer = frei.
    Code 'laenge' laesst sich durch einen Bild-Umbau nicht beheben (Ton steht fest)."""
    v = []
    if messung["erster"] > HART["erster"]:
        v.append({"code": "erster", "text": f"erster Bildwechsel erst bei {messung['erster']} s (Pflicht: spaetestens {HART['erster']} s)"})
    if messung.get("laengste", 0) > HART["laengste"]:
        v.append({"code": "laengste", "text": f"ein Bild steht {messung['laengste']} s (Pflicht: hoechstens {HART['laengste']} s ohne Wechsel)"})
    if messung.get("bild0_streuung", HART["bild0"]) < HART["bild0"]:
        v.append({"code": "frame0", "text": "erstes Bild ist leer, der Hook muss ab Bild 0 sichtbar sein"})
    hook = hook_text(props or {})
    if not hook:
        v.append({"code": "hook", "text": "kein Hook-Text in Frame 0 (props)"})
    zeilen = (script or {}).get("zeilen") or [""]
    if hook and "cover" in props and hook != str(zeilen[0]).strip():
        v.append({"code": "hook", "text": "Titelbild weicht vom geprüften Einstieg ab"})
    if not cta_ok(zeilen[-1]):
        v.append({"code": "cta", "text": "letzte Zeile ist kein Keyword-CTA ('Kommentiere „WORT“' / 'Comment WORD')"})
    lo, hi = (cfg or {}).get("laenge", [12, 45])
    if not lo <= messung["dauer"] <= hi:
        v.append({"code": "laenge", "text": f"Laenge {messung['dauer']} s ausserhalb {lo}-{hi} s"})
    return v


def frame0_hash(video, n=16):
    """dHash (n*n Bit) von Frame 0 als Hex-String. Nur Pillow, kein neues Paket."""
    from PIL import Image
    png = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True).stdout
    with Image.open(io.BytesIO(png)) as bild:
        px = bild.convert("L").resize((n + 1, n)).tobytes()
    bits = "".join("1" if px[r * (n + 1) + c] > px[r * (n + 1) + c + 1] else "0" for r in range(n) for c in range(n))
    return f"{int(bits, 2):0{n * n // 4}x}"


def hash_abstand(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def konto_von(nische):
    k = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    return next((n for n, v in k.items() if nische in v.get("nischen", []) and v.get("aktiv")), None)


def letzte_posts(konto, n=8, vor=None):
    """Die letzten n Eintraege dieses Kontos aus posted.json (optional nur vor Zeitpunkt `vor`)."""
    p = ROOT / "posted.json"
    posted = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    liste = [v for v in posted.values() if v.get("konto") == konto and (vor is None or str(v.get("zeit", "")) < vor)]
    return sorted(liste, key=lambda v: str(v.get("zeit", "")))[-n:]


def aehnlich(hook, thema, frueher):
    """Hook/Thema-Teil der harten Sperren - billig, laeuft schon VOR dem Rendern (Review 12.12.: spart Budget und Kontingent)."""
    for v in frueher:
        for feld, neu in (("hook", hook), ("thema", thema)):
            j = jaccard(neu, v.get(feld))
            if j >= JACCARD_GRENZE:
                return f"{feld.capitalize()} zu aehnlich zu '{str(v.get('titel'))[:50]}' (Jaccard {j:.2f})"
    return None


def harte_sperren(video, hook, thema, frueher):
    """S1b: Code-Tore vor dem Upload. Liefert (Grund oder None, frame0_hash)."""
    h = frame0_hash(video)
    for v in frueher:
        if v.get("frame0_hash") and hash_abstand(h, v["frame0_hash"]) <= HASH_GRENZE:
            return f"Frame 0 fast gleich wie '{str(v.get('titel'))[:50]}' ({hash_abstand(h, v['frame0_hash'])}/256 Bit)", h
    return aehnlich(hook, thema, frueher), h


# ------------------------------------------------------------------ Bilder fuers Modell
def _raster(video, ziel):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", "fps=1,scale=216:384,tile=8x5", "-frames:v", "1", str(ziel)],
                   check=True)
    return ziel


def _bild_check(video, ordner):
    """Links Frame 0 gross, rechts das 1-fps-Raster (bis 40 s)."""
    f0, ras, ziel = ordner / "_f0.jpg", _raster(video, ordner / "raster.jpg"), ordner / "_check.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-frames:v", "1", "-vf", "scale=1080:1920", str(f0)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f0), "-i", str(ras), "-filter_complex",
                    "[0]scale=-2:1280[a];[1]scale=-2:1280[b];[a][b]hstack", str(ziel)], check=True)
    return ziel


def _bild_check_archiv(ordner):
    """Wie _bild_check, aber aus den archivierten Bildern (frame0.jpg, raster.jpg) statt aus der Videodatei."""
    ziel = ordner / "_check.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ordner / "frame0.jpg"), "-i", str(ordner / "raster.jpg"), "-filter_complex",
                    "[0]scale=-2:1280[a];[1]scale=-2:1280[b];[a][b]hstack", str(ziel)], check=True)
    return ziel


def archivieren(ordner, nische, basis=None):
    """Nico 12.12.: Frame 0 + Kontaktbogen jedes gebauten Videos dauerhaft im Repo (gf/archiv/<datum>_<slug>/), klein als JPG,
    plus Messwerte fuer P1-P4 und Hook -> kalibrieren.py braucht weder Videodatei noch Download von TikTok.
    Nur gepostete Videos ins Repo (basis=None -> ARCHIV); gesperrte bekommen basis=<Videoordner> (gitignored, nur Actions-Artefakt).
    Raster 8x5 Bilder, RASTER_BREITE px breit; Frame 0 540x960."""
    import datetime
    video = ordner / "video.mp4"
    s = json.loads((ordner / "script.json").read_text(encoding="utf-8")) if (ordner / "script.json").exists() else {}
    if not video.exists():
        raise FileNotFoundError(f"kein video.mp4 in {ordner.name}")
    ziel = ARCHIV / ordner.name if basis is None else basis / "archiv"
    ziel.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-frames:v", "1", "-vf", "scale=540:960", "-q:v", str(JPG_QV),
                    str(ziel / "frame0.jpg")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", f"fps=1,scale={RASTER_BREITE // 8}:-2,tile=8x5",
                    "-frames:v", "1", "-q:v", str(JPG_QV), str(ziel / "raster.jpg")], check=True)
    meta = {"nische": nische, "ordner": ordner.name, "titel": s.get("titel"), "thema": s.get("thema"),
            "hook": (s.get("zeilen") or [""])[0], "frame0_hash": frame0_hash(video), "messung": messen(video),
            "gebaut": f"{datetime.datetime.now():%Y-%m-%d %H:%M}"}
    (ziel / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    return ziel


def archiv_datum(eintrag):
    """Datum eines Archiv-Eintrags aus dem Ordnernamen <YYYY-MM-DD>_<slug>; None, wenn nicht lesbar."""
    import datetime
    try:
        return datetime.date.fromisoformat(eintrag.name[:10])
    except ValueError:
        return None


def archiv_aufraeumen(tage=None, heute=None):
    """Sonntagslauf: Eintraege aelter als ARCHIV_TAGE aus dem Repo-Archiv entfernen. Liefert die entfernten Namen."""
    import datetime, shutil
    grenze = (heute or datetime.date.today()) - datetime.timedelta(days=tage or ARCHIV_TAGE)
    weg = []
    for e in sorted(ARCHIV.glob("*/")) if ARCHIV.exists() else []:
        d = archiv_datum(e)
        if d and d < grenze:
            shutil.rmtree(e)
            weg.append(e.name)
    return weg


def _bild_paar(raster_neu, raster_ref, ordner):
    ziel = ordner / "_paar.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raster_neu), "-i", str(raster_ref), "-filter_complex",
                    "[0]scale=-2:1100[a];[1]scale=-2:1100[b];[a][b]hstack", str(ziel)], check=True)
    return ziel


def referenz(nische, ausser=None):
    """Raster eines echten Top-Videos des Kanals (nicht das gepruefte selbst)."""
    meta = json.loads((REFERENZ / "meta.json").read_text(encoding="utf-8")) if (REFERENZ / "meta.json").exists() else {}
    for r in meta.get(nische, []):
        if r["id"] != ausser and (REFERENZ / r["datei"]).exists():
            return REFERENZ / r["datei"], r
    return None, None


def _vision(text, bild, warten):
    """Wie video_kritik: Gemini, dann FreeLLM; ein Modell, das am Video mitgeschrieben hat, zaehlt nicht."""
    import time
    b64 = base64.b64encode(bild.read_bytes()).decode()
    for runde in range(3 if warten else 1):
        for name, frag in (("Gemini", kritiker_video._gemini), ("FreeLLM", kritiker_video._freellm)):
            try:
                txt = frag(text, b64)
                if not txt:
                    continue
                modell = kritiker_video.LETZTES_MODELL[0]
                if modell and modell in auto.GENUTZTE_MODELLE:
                    print(f"  Kritiker {name} ({modell}) hat am Video mitgeschrieben -> zaehlt nicht")
                    continue
                u = gehirn._json(txt)
                u = next((x for x in u if isinstance(x, dict)), {}) if isinstance(u, list) else u
                if isinstance(u, dict) and u:
                    return u, modell
            except Exception as e:
                kritiker_video.LETZTER_FEHLER[0] = f"{name}: {str(e)[:100]}"
                print(f"  Kritiker {name} ausgefallen: {str(e)[:100]}")
        if warten and runde < 2:
            time.sleep(60 * (runde + 1))
    return None, None


def letzte_frame0(nische, ausser=None, n=8):
    """S2.3: Frame-0-Bilder der letzten n Videos des Kanals: gepostete aus dem Archiv, im Trockenlauf (GF_POSTEN=0) auch
    die lokalen Entwuerfe (<Videoordner>/archiv/frame0.jpg). Aelteste zuerst."""
    import datetime, os
    kand = []
    for meta in ARCHIV.glob("*/meta.json"):
        try:
            m = json.loads(meta.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if m.get("nische") == nische and (meta.parent / "frame0.jpg").exists():
            kand.append((str(m.get("gebaut", "")), meta.parent / "frame0.jpg"))
    if os.environ.get("GF_POSTEN", "1") != "1":
        for f in (auto.OUT / nische).glob("*/archiv/frame0.jpg"):   # Codex 13.12.: gleiches Format wie 'gebaut', sonst falsche Reihenfolge
            kand.append((f"{datetime.datetime.fromtimestamp(f.stat().st_mtime):%Y-%m-%d %H:%M}", f))
    kand = [k for k in kand if not (ausser and pathlib.Path(ausser) in k[1].parents)]
    return [f for _, f in sorted(kand, key=lambda k: k[0])][-n:]


def frame0_bogen(video, frueher, ziel):
    """Kontaktbogen 3x3: oben links Frame 0 des neuen Videos (gelb umrandet, 'NEW'), daneben bis zu 8 fruehere Frame 0."""
    from PIL import Image, ImageDraw
    png = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True).stdout
    bilder = [Image.open(io.BytesIO(png)).convert("RGB")] + [Image.open(f).convert("RGB") for f in frueher[-8:]]
    w, h = 270, 480
    bogen = Image.new("RGB", (3 * w, 3 * h), "black")
    for i, b in enumerate(bilder):
        x, y = (i % 3) * w, (i // 3) * h
        bogen.paste(b.resize((w, h)), (x, y))
        d = ImageDraw.Draw(bogen)
        d.rectangle([x, y, x + 60, y + 24], fill="yellow" if i == 0 else "white")
        d.text((x + 6, y + 6), "NEW" if i == 0 else str(i), fill="black")
        if i == 0:
            d.rectangle([x, y, x + w - 1, y + h - 1], outline="yellow", width=6)
    bogen.save(ziel, quality=80)
    return ziel


def vielfalt(ordner, nische, warten=True):
    """S2.3 Vielfalts-Kritiker: wirkt Frame 0 wie eine Wiederholung eines der letzten 8? Nur Hinweis fuer den Umbau
    (Note bleibt unberuehrt, harte Sperre ist der Frame-0-Hash). -> {wiederholung, aehnlich_zu, warum, verglichen} oder None."""
    video = ordner / "video.mp4"
    frueher = letzte_frame0(nische, ausser=ordner)
    if not video.exists() or not frueher:
        return None
    bogen = frame0_bogen(video, frueher, ordner / "_frame0_bogen.jpg")
    t = ("Contact sheet of TikTok first frames of ONE channel. Tile 'NEW' (yellow, top left) is the new video; tiles 1-"
         f"{len(frueher)} are the channel's previous videos. Would a follower think NEW is a repeat: same layout, same headline "
         "wording or style, same main picture? Different topic alone is not enough to count as different.\n"
         'Return ONLY JSON: {"wiederholung": true|false, "aehnlich_zu": <tile number or 0>, "warum": "one sentence"}')
    u, modell = _vision(t, bogen, warten)
    if not u:
        return None
    w = u.get("wiederholung") is True or str(u.get("wiederholung")).lower() in ("true", "yes", "ja")
    return {"wiederholung": w, "aehnlich_zu": u.get("aehnlich_zu"), "warum": str(u.get("warum", ""))[:160],
            "verglichen": len(frueher), "kritiker": modell}


# ------------------------------------------------------------------ Gesamturteil
def pruefen(ordner, thema, hook, nische, stil=None, frueher=None, referenz_ausser=None, warten=True):
    """Liefert {note, punkte{P1..P10: {ok, warum}}, vergleich, probleme[...]} oder None (Kritiker nicht erreichbar)."""
    video = ordner / "video.mp4"
    archiv = not video.exists() and (ordner / "meta.json").exists()   # Kalibrierung: Archiv-Eintrag statt Videodatei
    m = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))["messung"] if archiv else messen(video)
    frueher = frueher or []
    j_max = max([max(jaccard(hook, v.get("hook")), jaccard(thema, v.get("thema"))) for v in frueher] or [0.0])
    punkte = {
        "P1": {"ok": m["erster"] <= 1.5, "warum": f"erster Wechsel bei {m['erster']} s"},
        "P2": {"ok": m["abstand"] <= 3.0, "warum": f"{m['schnitte']} Wechsel in {m['dauer']} s, alle {m['abstand']} s"},
        "P3": {"ok": m["stand_max"] <= 2.0, "warum": f"laengste stehende Einstellung {m['stand_max']} s"},
        "P4": {"ok": 12 <= m["dauer"] <= 45, "warum": f"{m['dauer']} s"},
        "P5": {"ok": j_max < JACCARD_GRENZE, "warum": f"groesste Aehnlichkeit zu den letzten {len(frueher)}: {j_max:.2f}"},
    }
    stil = stil or "a bright, playful AI-tips channel"
    text = (f"You check a TikTok video of {stil}. Topic: {thema}. Spoken hook: {hook}\n"
            "The image shows LEFT: frame 0 (what the viewer sees in the first split second), RIGHT: one frame per second, "
            "left to right, row by row (subtitles are burned in).\n"
            "Answer each check strictly with true/false and one short reason. Do not give an overall score.\n"
            + "".join(f"{k}: {v}\n" for k, v in PUNKTE.items() if k in ("P6", "P7", "P8", "P9", "P10"))
            + "For P6 and P10 also copy the EXACT visible on-screen text into 'text' (frame 0 hook text / call to action text in the "
              "last frames); write \"\" if there is none. Do not paraphrase.\n"
            + 'Return ONLY JSON: {"P6": {"ok": true, "text": "...", "warum": "..."}, "P7": {...}, "P8": {...}, "P9": {...}, '
              '"P10": {"ok": false, "text": "...", "warum": "..."}}')
    u, modell = _vision(text, _bild_check_archiv(ordner) if archiv else _bild_check(video, ordner), warten)
    if not u:
        return None
    for k in ("P6", "P7", "P8", "P9", "P10"):
        e = u.get(k) if isinstance(u.get(k), dict) else {}
        punkte[k] = {"ok": e.get("ok") is True or str(e.get("ok")).lower() in ("true", "ja", "yes"), "warum": str(e.get("warum", "keine Antwort"))[:160]}
    # Kalibrierung 12.12.: Das Bildmodell sagte fast immer "ja" (Echoes Top 9,2 / Flop 8,75). P6/P10 deshalb nur mit woertlichem
    # Zitat, das der Code prueft: P6 = 1-10 Woerter Hook-Text in Frame 0, P10 = "Kommentiere/Comment ... WORT" in Grossbuchstaben.
    t6 = str((u.get("P6") or {}).get("text", "") if isinstance(u.get("P6"), dict) else "")
    t10 = str((u.get("P10") or {}).get("text", "") if isinstance(u.get("P10"), dict) else "")
    punkte["P6"]["ok"] = punkte["P6"]["ok"] and 1 <= len(t6.split()) <= 10
    punkte["P6"]["warum"] = f"Frame-0-Text: '{t6[:60]}' | " + punkte["P6"]["warum"]
    punkte["P10"]["ok"] = cta_ok(t10)
    punkte["P10"]["warum"] = f"CTA-Text: '{t10[:60]}' | " + punkte["P10"]["warum"]
    vergleich, ref_info = None, None
    ref, ref_info = referenz(nische, referenz_ausser)
    if ref:
        t2 = (f"Two TikTok videos of the same channel ({stil}), each as one frame per second. LEFT = NEW video, RIGHT = a real "
              "top-performing video of the channel. Would a scrolling viewer rather stop and keep watching the NEW one? Judge hook in "
              "the first frames, visual variety, readability and pacing.\n"
              'Return ONLY JSON: {"urteil": "besser"|"gleich"|"schlechter", "warum": "one sentence"}')
        v, _ = _vision(t2, _bild_paar(ordner / "raster.jpg", ref, ordner), warten)
        if v and str(v.get("urteil", "")).lower() in ("besser", "gleich", "schlechter"):
            vergleich = {"urteil": str(v["urteil"]).lower(), "warum": str(v.get("warum", ""))[:160], "gegen": ref_info.get("titel")}
    try:   # Review 13.12.: optionaler Hinweis, darf die Pruefung nie abbrechen
        viel = vielfalt(ordner, nische, warten) if not archiv else None
    except Exception as e:
        print(f"  Vielfalts-Kritiker ausgefallen: {str(e)[:100]}")
        viel = None
    bestanden = sum(1 for p in punkte.values() if p["ok"])
    note = 10 * bestanden / len(PUNKTE) + {"besser": 1, "gleich": 0, "schlechter": -1}.get((vergleich or {}).get("urteil"), 0)
    note = round(min(10.0, max(0.0, note)), 1)
    probleme = [f"{k} {PUNKTE[k]}: {p['warum']}" for k, p in punkte.items() if not p["ok"]]
    if vergleich and vergleich["urteil"] == "schlechter":
        probleme.append(f"schwaecher als Top-Video: {vergleich['warum']}")
    if viel and viel["wiederholung"]:   # S2.3: Hinweis an den Umbau, Note unveraendert
        probleme.append(f"Frame 0 wirkt wie eine Wiederholung von Video {viel['aehnlich_zu']} der letzten {viel['verglichen']}: "
                        f"{viel['warum']} -> anderes Layout, anderes Hauptbild, andere Hook-Optik")
    kritiker_video.LETZTES_MODELL[0] = modell
    u = {"note": note, "bestanden": bestanden, "punkte": punkte, "vergleich": vergleich, "messung": m, "probleme": probleme,
         "kritiker": modell, "vielfalt": viel}
    (ordner / "video_kritik.json").write_text(json.dumps(u, indent=1, ensure_ascii=False), encoding="utf-8")
    import os
    if os.environ.get("GITHUB_ACTIONS") != "true":   # oeffentliche Logs: keine Noten
        print(f"  Pruef-Kritiker ({modell}): {bestanden}/10 Punkte, Vergleich {(vergleich or {}).get('urteil')} -> Note {note}")
    return u
