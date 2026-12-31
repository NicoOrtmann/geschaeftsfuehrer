"""ElevenLabs-Abteilung: Stimme mit echten Wortzeiten, Soundeffekte und Musik (Nicos Starter-Abo).
Alles wird gecacht (gleicher Text + Stimme = keine neuen Credits). Ein Waechter laesst immer eine Reserve stehen."""
import base64, hashlib, json, pathlib, subprocess, time, urllib.request

ROOT = pathlib.Path(__file__).parent
CACHE = ROOT / "work" / "el-cache"
API = "https://api.elevenlabs.io"
SPIELRAUM = 2           # ein Tag darf bis zum Doppelten ausgeben; das Budget der Folgetage sinkt dadurch von selbst
RESERVE = 1500          # so viele Zeichen bleiben immer uebrig (Nicos eigene Try-AI-Folgen)


def _key():
    from auto import env_key
    k = env_key("ELEVENLABS_API_KEY")
    if not k:
        raise RuntimeError("ELEVENLABS_API_KEY fehlt")
    return k


def _req(pfad, body=None, roh=False, timeout=240):
    r = urllib.request.Request(API + pfad, json.dumps(body).encode() if body is not None else None,
                               {"xi-api-key": _key(), "Content-Type": "application/json"})
    try:
        d = urllib.request.urlopen(r, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ElevenLabs {e.code}: {e.read()[:300]!r}")
    return d if roh else json.loads(d)


def kontingent():
    """Freie Zeichen/Credits im aktuellen Abrechnungszeitraum."""
    s = _req("/v1/user/subscription")
    return s["character_limit"] - s["character_count"], s


LETZTE_ZEICHEN = [0]   # S1: verbrauchte Zeichen des letzten tts()-Aufrufs (0 bei Cache-Treffer)
VERBRAUCH = ROOT / "el_verbrauch.json"   # wird in der Cloud mit dem Zustand zurueckgeschrieben


def tagesbudget(frei, sub):
    """S1 Stimmen-Budget: Tageslimit Zeichen = Restzeichen / Tage bis Reset (ohne Reserve).
    Darueber -> Ausweichstimme. Damit das Abo nie mitten im Monat leer ist."""
    import datetime
    heute = datetime.date.today().isoformat()
    v = json.loads(VERBRAUCH.read_text(encoding="utf-8")) if VERBRAUCH.exists() else {}
    reset = sub.get("next_character_count_reset_unix") or 0
    tage = max(1.0, (reset - time.time()) / 86400) if reset else 30.0
    # S1: Tageslimit = Restzeichen zu Tagesbeginn / Tage bis Reset. frei ist schon um den heutigen Verbrauch kleiner -> zuruecklegen.
    budget = int((frei + v.get(heute, 0) - RESERVE) / tage)
    return v.get(heute, 0), budget


def buchen(n):
    import datetime
    heute = datetime.date.today().isoformat()
    v = json.loads(VERBRAUCH.read_text(encoding="utf-8")) if VERBRAUCH.exists() else {}
    v[heute] = v.get(heute, 0) + n
    VERBRAUCH.parent.mkdir(parents=True, exist_ok=True)
    VERBRAUCH.write_text(json.dumps(v, indent=1), encoding="utf-8")


def _cache(art, daten):
    CACHE.mkdir(parents=True, exist_ok=True)
    return CACHE / f"{art}_{hashlib.sha1(json.dumps(daten, sort_keys=True).encode()).hexdigest()[:16]}"


def tts(zeilen, stimme, ordner):
    """Ein Durchgang mit Wortzeiten. stimme = {voice_id, modell, stability, similarity, style, speed}.
    Liefert (wav 44,1 kHz, woerter [(s, e, wort)])."""
    text = " ".join(z.strip() for z in zeilen)
    body = {"text": text, "model_id": stimme.get("modell", "eleven_v4"),
            "voice_settings": {"stability": stimme.get("stability", 0.45), "similarity_boost": stimme.get("similarity", 0.8),
                               "style": stimme.get("style", 0.35), "use_speaker_boost": True, "speed": stimme.get("speed", 1.0)}}
    c = _cache("tts", [stimme["voice_id"], body]).with_suffix(".json")
    LETZTE_ZEICHEN[0] = 0
    if c.exists():
        j = json.loads(c.read_text(encoding="utf-8"))
        print("  ElevenLabs: Cache-Treffer, keine Credits")
    else:
        frei, sub = kontingent()
        heute, budget = tagesbudget(frei, sub)
        if frei - len(text) < RESERVE:
            raise RuntimeError(f"ElevenLabs-Kontingent knapp ({frei} frei) -> Reserve bleibt")
        if heute + len(text) > SPIELRAUM * budget:   # 31.12.: 57 Zeichen fehlten, obwohl 38.000 frei waren
            raise RuntimeError(f"ElevenLabs-Tageslimit erreicht ({heute} + {len(text)} > {budget} Zeichen) -> Ausweichstimme")
        j = _req(f"/v1/text-to-speech/{stimme['voice_id']}/with-timestamps?output_format=mp3_44100_128", body)
        c.write_text(json.dumps(j), encoding="utf-8")
        buchen(len(text))
        LETZTE_ZEICHEN[0] = len(text)
        import os
        print(f"  ElevenLabs: {len(text)} Zeichen ({heute + len(text)}/{budget} Tagesbudget, {frei - len(text)} frei)"
              if os.environ.get("GITHUB_ACTIONS") != "true" else "  ElevenLabs: ok")   # oeffentliche Logs: keine Kontozahlen
    al = j.get("alignment") or j.get("normalized_alignment")
    woerter, cur = [], None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                woerter.append(cur); cur = None
            continue
        cur = [s, e, ch] if cur is None else [cur[0], e, cur[2] + ch]
    if cur:
        woerter.append(cur)
    mp3 = ordner / "_el_roh.mp3"
    mp3.write_bytes(base64.b64decode(j["audio_base64"]))
    wav = ordner / "stimme_elevenlabs.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)], check=True)
    mp3.unlink()
    return wav, [(round(a, 3), round(b, 3), w) for a, b, w in woerter]


def sfx(text, ziel, dauer=None, influence=0.45):
    """Soundeffekt einmal erzeugen (Datei bleibt liegen)."""
    ziel = pathlib.Path(ziel)
    if ziel.exists():
        return ziel
    body = {"text": text, "prompt_influence": influence, "model_id": "eleven_text_to_sound_v2"}
    if dauer:
        body["duration_seconds"] = dauer
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(_req("/v1/sound-generation?output_format=mp3_44100_128", body, roh=True))
    return ziel


def musik(prompt, ziel, sekunden=45):
    ziel = pathlib.Path(ziel)
    if ziel.exists():
        return ziel
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(_req("/v1/music?output_format=mp3_44100_128",
                          {"prompt": prompt, "music_length_ms": int(sekunden * 1000), "force_instrumental": True},
                          roh=True, timeout=400))
    return ziel
