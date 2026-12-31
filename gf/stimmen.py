"""Stimmen-Abteilung: Kokoro (Open Source, lokal/Cloud) und Gemini TTS (Google-Key) erzeugen dieselbe Sprechfassung,
ein Gemini-Hoer-Kritiker waehlt die natuerlichere. Fallback: Edge-TTS.
Liefert Wortzeiten [(start, ende, wort)] fuer die Untertitel: jede Zeile wird einzeln gesprochen (exakte Zeilenzeiten),
die Woerter innerhalb einer Zeile werden nach Zeichenlaenge verteilt."""
import base64, io, json, os, pathlib, re, subprocess, time, urllib.error, urllib.request, wave

ROOT = pathlib.Path(__file__).parent
MODELLE = ROOT.parent / ".modelle"
PAUSE = 0.22
GOOGLE = "https://generativelanguage.googleapis.com/v1beta"
TTS_BUDGET_S = 90


def _env(n):
    try:
        from auto import env_key
        return env_key(n)
    except Exception:
        return os.environ.get(n)


def _wav_schreiben(pfad, samples_int16, sr):
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(samples_int16)


def _dauer(pfad):
    with wave.open(str(pfad)) as w:
        return w.getnframes() / w.getframerate()


# ------------------------------------------------------------------ Kokoro
def _kokoro():
    from kokoro_onnx import Kokoro
    MODELLE.mkdir(exist_ok=True)
    basis = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    for f in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        if not (MODELLE / f).exists():
            urllib.request.urlretrieve(basis + f, MODELLE / f)
    return Kokoro(str(MODELLE / "kokoro-v1.0.onnx"), str(MODELLE / "voices-v1.0.bin"))


def kokoro_zeile(text, stimme, ziel, _cache={}):
    import numpy as np
    if "k" not in _cache:
        _cache["k"] = _kokoro()
    samples, sr = _cache["k"].create(text, voice=stimme, speed=1.12, lang="en-us")
    _wav_schreiben(ziel, (np.clip(samples, -1, 1) * 32767).astype("int16").tobytes(), sr)


# ------------------------------------------------------------------ Gemini TTS
def _google_modelle(_cache={}):
    if "m" not in _cache:
        key = _env("GEMINI_API_KEY")
        d = json.load(urllib.request.urlopen(f"{GOOGLE}/models?key={key}&pageSize=200", timeout=30))
        _cache["m"] = [m["name"].split("/")[-1] for m in d.get("models", [])]
    return _cache["m"]


def gemini_tts_modell():
    tts = [m for m in _google_modelle() if "tts" in m]
    return sorted(tts, key=lambda m: ("pro" in m, m), reverse=True)[0] if tts else None


def gemini_zeile(text, stimme, ziel, stil=""):
    frist = time.monotonic() + TTS_BUDGET_S
    key, modell = _env("GEMINI_API_KEY"), gemini_tts_modell()
    if not key or not modell:
        raise RuntimeError("kein Gemini-Key oder TTS-Modell")
    body = {"contents": [{"parts": [{"text": (stil + ": " if stil else "") + text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": stimme}}}}}
    for v in range(2):
        rest = frist - time.monotonic()
        if rest <= 1:
            raise TimeoutError("Gemini-TTS: Zeitbudget aufgebraucht")
        try:
            r = urllib.request.Request(f"{GOOGLE}/models/{modell}:generateContent?key={key}", json.dumps(body).encode(),
                                       {"Content-Type": "application/json"})
            j = json.load(urllib.request.urlopen(r, timeout=rest))
            teil = j["candidates"][0]["content"]["parts"][0]["inlineData"]
            sr = int(re.search(r"rate=(\d+)", teil.get("mimeType", "rate=24000")).group(1))
            _wav_schreiben(ziel, base64.b64decode(teil["data"]), sr)
            return
        except Exception as e:
            if v == 1 or (isinstance(e, urllib.error.HTTPError) and e.code < 500):
                raise
            print(f"    Gemini-TTS Versuch {v+1}: {e}")
            if frist - time.monotonic() <= 6:
                raise
            time.sleep(5)


# ------------------------------------------------------------------ Edge (Fallback)
def edge_zeile(text, stimme, ziel):
    import asyncio, edge_tts
    mp3 = pathlib.Path(str(ziel) + ".mp3")
    asyncio.run(edge_tts.Communicate(text, stimme).save(str(mp3)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "24000", str(ziel)], check=True)
    mp3.unlink()


# ------------------------------------------------------------------ Zusammensetzen
def gemini_ganz(zeilen, stimme, ordner, stil=""):
    """Ein Aufruf, dann Zeilengrenzen ueber die laengsten Sprechpausen (silencedetect)."""
    wav = ordner / "stimme_gemini_roh.wav"
    gemini_zeile("\n".join(zeilen), stimme, wav, stil)
    d = _dauer(wav)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", "silencedetect=n=-38dB:d=0.18", "-f", "null", "-"],
                       capture_output=True, text=True)
    stille = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: ([\d.]+)", r.stderr),
                                                    re.findall(r"silence_end: ([\d.]+)", r.stderr))]
    stille = [s for s in stille if 0.3 < s[0] < d - 0.3]
    beste = sorted(sorted(stille, key=lambda s: s[1] - s[0], reverse=True)[:len(zeilen) - 1])
    if len(beste) == len(zeilen) - 1:
        grenzen = [0.0] + [(a + b) / 2 for a, b in beste] + [d]
    else:   # Notfall: nach Zeichen verteilen
        gesamt = sum(len(z) for z in zeilen)
        grenzen, t = [0.0], 0.0
        for z in zeilen:
            t += len(z) / gesamt * d
            grenzen.append(t)
    woerter = []
    for z, s, e in zip(zeilen, grenzen, grenzen[1:]):
        ws = z.split()
        gesamt = sum(len(w) + 1 for w in ws)
        pos, spanne = s + 0.08, max(e - s - 0.2, 0.3)
        for w in ws:
            anteil = (len(w) + 1) / gesamt * spanne
            woerter.append((pos, pos + anteil * 0.95, w))
            pos += anteil
    ziel = ordner / "stimme_gemini.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ar", "44100", "-ac", "1", str(ziel)], check=True)
    wav.unlink(missing_ok=True)
    return ziel, woerter


def sprechfassung(zeilen, motor, stimme, ordner, stil=""):
    if motor == "gemini":
        return gemini_ganz(zeilen, stimme, ordner, stil)
    """Spricht jede Zeile einzeln, setzt mit kurzen Pausen zusammen. Liefert (wav, woerter)."""
    teile, woerter, t = [], [], 0.0
    for i, z in enumerate(zeilen):
        p = ordner / f"_{motor}_{i:02d}.wav"
        {"kokoro": kokoro_zeile, "gemini": lambda a, b, c: gemini_zeile(a, b, c, stil), "edge": edge_zeile}[motor](z, stimme, p)
        d = _dauer(p)
        ws = z.split()
        gesamt = sum(len(w) + 1 for w in ws)
        pos = t + 0.05
        for w in ws:
            anteil = (len(w) + 1) / gesamt * (d - 0.1)
            woerter.append((pos, pos + anteil * 0.95, w))
            pos += anteil
        teile.append(p)
        t += d + PAUSE
    liste = ordner / f"_{motor}_liste.txt"
    stille = ordner / "_stille.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(PAUSE),
                    str(stille)], check=True)
    liste.write_text("".join(f"file '{p.name}'\nfile '{stille.name}'\n" for p in teile), encoding="utf-8")
    ziel = ordner / f"stimme_{motor}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", liste.name,
                    "-ar", "44100", "-ac", "1", ziel.name], cwd=ordner, check=True)
    for p in teile + [liste]:
        p.unlink(missing_ok=True)
    return ziel, woerter


def hoer_kritiker(kandidaten, thema):
    """Gemini hoert beide Fassungen und waehlt. kandidaten = {name: wav}. Liefert (name, begruendung)."""
    key = _env("GEMINI_API_KEY")
    modelle = [m for m in _google_modelle() if "flash" in m and not any(x in m for x in ("tts", "image", "live", "embedding"))]
    if not key or not modelle or len(kandidaten) < 2:
        return next(iter(kandidaten)), "kein Kritiker verfuegbar"
    teile = [{"text": f"You are a voice director for a TikTok channel about: {thema}. Listen to each narration and pick the one "
                      "that sounds most like a real, gripping human storyteller (natural rhythm, emotion, clear pronunciation, "
                      'no robotic artifacts). Return ONLY JSON: {"wahl": "<name>", "noten": {"<name>": 1-10}, "grund": "..."}'}]
    for name, wav in kandidaten.items():
        mp3 = wav.with_suffix(".probe.mp3")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-t", "25", "-b:a", "64k", str(mp3)], check=True)
        teile += [{"text": f"Narration '{name}':"}, {"inlineData": {"mimeType": "audio/mp3",
                                                                    "data": base64.b64encode(mp3.read_bytes()).decode()}}]
        mp3.unlink()
    for m in sorted(modelle, reverse=True)[:4]:
        try:
            r = urllib.request.Request(f"{GOOGLE}/models/{m}:generateContent?key={key}",
                                       json.dumps({"contents": [{"parts": teile}]}).encode(), {"Content-Type": "application/json"})
            txt = json.load(urllib.request.urlopen(r, timeout=120))["candidates"][0]["content"]["parts"][0]["text"]
            d = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
            if d.get("wahl") in kandidaten:
                return d["wahl"], f"{m}: {d.get('noten')} {d.get('grund', '')[:200]}"
        except Exception as e:
            print(f"    Hoer-Kritiker {m}: {e}")
    return next(iter(kandidaten)), "Kritiker ausgefallen"


LETZTE_INFO = {}   # S1: el_zeichen + ausweichstimme des letzten Aufrufs -> script.json -> Tagesbericht


def skriptnote(wert):
    if isinstance(wert, bool) or not isinstance(wert, (float, int, str)):
        return None
    try:
        zahl = float(wert)
    except (ValueError, OverflowError):
        return None
    return zahl if 1 <= zahl <= 10 else None


def sperre_vor_dienst(cfg, skript_note):
    """(Kürzel, Meldung), wenn schon vor dem ersten Dienstaufruf feststeht, dass ElevenLabs nicht spricht. Sonst None."""
    import noten, tonabnahme
    if cfg.get("nur_elevenlabs") and not tonabnahme.profil("elevenlabs", cfg):
        return "stimmprofil_fehlt", "Stimmprofil fehlt"
    note = skriptnote(skript_note)
    if cfg.get("elevenlabs") and noten.sperrt(note, cfg):
        if note is None:
            return "skript_note_fehlt", "Skript-Note fehlt"
        return "skript_note_unter_8", f"Skript-Note {note} < {noten.mindest(cfg)} -> kein ElevenLabs (Stimmen-Budget)"


def freigabe(cfg, skript_note):
    """Gleiche Entscheidung wie in stimme(), aber vor Bildregie, Downloads und Videoordner."""
    sperre = sperre_vor_dienst(cfg, skript_note)
    if sperre and cfg.get("nur_elevenlabs"):
        raise RuntimeError(f"{sperre[1]} [{sperre[0]}], keine Ersatzstimme")


def stimme(zeilen, cfg, ordner, thema, skript_note=None):
    """Erzeugt alle verfuegbaren Fassungen, Kritiker waehlt, schreibt voice.mp3. Liefert (woerter, art, kritik).
    Mit cfg["elevenlabs"] spricht ElevenLabs (Nicos Abo, echte Wortzeiten) im Tageslimit (S1); die Skript-Note sperrt nur laut noten.sperrt;
    sonst Ausweichstimme (Gemini-TTS, sonst bisheriger Fallback), in LETZTE_INFO["ausweichstimme"] markiert."""
    import noten, tonabnahme
    soll_motor = "elevenlabs" if cfg.get("elevenlabs") or cfg.get("nur_elevenlabs") else "gemini"
    skript_note = skriptnote(skript_note)
    LETZTE_INFO.clear()
    LETZTE_INFO.update(soll_motor=soll_motor, soll_profil=tonabnahme.profil(soll_motor, cfg))
    LETZTE_INFO.update(el_zeichen=0, ausweichstimme=None, skript_note=skript_note)
    if cfg.get("elevenlabs") and not noten.pflicht(cfg) and not noten.genuegt(skript_note, cfg):
        print("  Skript-Note fehlt oder unter Mindestnote, Noten-Sperre aus -> nur protokolliert")
    grund, meldung = sperre_vor_dienst(cfg, skript_note) or (None, None)
    if grund and cfg.get("nur_elevenlabs"):
        LETZTE_INFO["sperrgrund"] = grund
        freigabe(cfg, skript_note)
    if cfg.get("elevenlabs"):
        try:
            if grund:
                raise RuntimeError(meldung)
            import elevenlabs
            sprechen, anzahl = zeilen, None
            if cfg.get("sprechfluss"):   # 31.12.: Zahlen und Abkuerzungen ausgeschrieben sprechen ('GB' wurde verschluckt)
                import ton
                sprechen, anzahl = ton.ausschreiben(zeilen)
            wav, w = elevenlabs.tts(sprechen, cfg["elevenlabs"], ordner)
            LETZTE_INFO["el_zeichen"] = elevenlabs.LETZTE_ZEICHEN[0]
            if anzahl:   # Pausen kuerzen, Tempo straffen, Zeiten zurueck auf die Woerter im Bild
                wav, w = ton.sprechfluss(wav, w, ordner)
                w = ton.zurueck(w, zeilen, anzahl)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                            "-ar", "44100", "-b:a", "192k", "voice.mp3"], cwd=ordner, check=True)
            print(f"  Stimme elevenlabs ({cfg['elevenlabs'].get('name', '')}): ok, {LETZTE_INFO['el_zeichen']} Zeichen")
            LETZTE_INFO["stimmprofil"] = tonabnahme.profil("elevenlabs", cfg)
            return w, "elevenlabs", "ElevenLabs " + cfg["elevenlabs"].get("name", "")
        except Exception as e:
            if not grund:
                grund = ("tageslimit" if "Tageslimit" in str(e) else "reserve" if "knapp" in str(e)
                         else "audio_verarbeitung" if isinstance(e, subprocess.SubprocessError) else "elevenlabs_fehler")
            LETZTE_INFO["sperrgrund"] = grund
            if cfg.get("nur_elevenlabs"):
                meldung = {"tageslimit": "Tageslimit", "reserve": "Reserve geschützt",
                           "audio_verarbeitung": "Lokale Tonverarbeitung fehlgeschlagen",
                           "elevenlabs_fehler": "ElevenLabs Dienstfehler"}.get(grund, str(e))
                raise RuntimeError(f"{meldung} [{grund}], keine Ersatzstimme") from None
            LETZTE_INFO["ausweichstimme"] = grund
            print(f"  AUSWEICHSTIMME statt ElevenLabs: {grund}")
    kandidaten, zeiten = {}, {}
    for motor, sname in (("kokoro", cfg.get("kokoro_stimme", "bm_george")), ("gemini", cfg.get("gemini_stimme", "Charon"))):
        if motor == "kokoro" and not cfg.get("kokoro_erlaubt"):
            continue   # Nico: Kokoro-Stimme geht nicht
        try:
            wav, w = sprechfassung(zeilen, motor, sname, ordner, cfg.get("sprechstil", ""))
            kandidaten[motor], zeiten[motor] = wav, w
            print(f"  Stimme {motor} ({sname}): ok")
        except Exception as e:
            print(f"  Stimme {motor} ausgefallen: {str(e)[:120]}")
    if not kandidaten:
        wav, w = sprechfassung(zeilen, "edge", cfg.get("voice", "en-GB-RyanNeural"), ordner)
        kandidaten["edge"], zeiten["edge"] = wav, w
    wahl, grund = hoer_kritiker(kandidaten, thema) if len(kandidaten) > 1 else (next(iter(kandidaten)), "nur eine Fassung")
    print(f"  Hoer-Kritiker waehlt: {wahl} ({grund[:120]})")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(kandidaten[wahl]), "-b:a", "192k", "voice.mp3"],
                   cwd=ordner, check=True)
    LETZTE_INFO["stimmprofil"] = tonabnahme.profil(wahl, cfg)
    if wahl != soll_motor and not LETZTE_INFO["ausweichstimme"]:
        LETZTE_INFO["ausweichstimme"] = "motorwechsel"
    return zeiten[wahl], wahl, grund
