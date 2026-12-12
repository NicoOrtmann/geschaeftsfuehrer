"""Look v2: FreeLLMAPI entwirft pro Zeile ein Bild -> Pollinations rendert es -> langsame Kamerafahrt,
ElevenLabs-Stimme mit Wortzeiten (Budget-Waechter, Fallback Edge-TTS), Untertitel darueber."""
import json, re, time, subprocess, urllib.request, urllib.parse, base64, pathlib

_LETZTE = 0.0
_POLL_LEER = False
_NV_AUS = False
_GEPRUEFT = False
BILD_TIMEOUT = 20            # Nico 12.12.: hoechstens 20 s je Bild (inkl. Wiederholungen); vorher ~2 Min. bei totem NVIDIA (410)
TOT = (401, 402, 403, 404, 410)   # diese Antworten = Quelle fuer den ganzen Lauf tot, sofort ueberspringen
NV_URL = "https://ai.api.nvidia.com/v1/genai/black-forest-labs/flux.1-schnell"


def _tot(e):
    import urllib.error
    return isinstance(e, urllib.error.HTTPError) and e.code in TOT


def quellen_pruefen():
    """Einmal pro Lauf: lebt das NVIDIA-Bildmodell? (GET auf den Endpunkt: 405/400 = lebt, 404/410 = abgeschaltet.)
    Pollinations hat keine billige Probe - dort schaltet die erste 402/40x-Antwort die Quelle fuer den Lauf ab."""
    global _GEPRUEFT, _NV_AUS
    if _GEPRUEFT:
        return
    _GEPRUEFT = True
    from auto import env_key
    nv = env_key("NVIDIA_API_KEY")
    if not nv:
        _NV_AUS = True
        return
    try:
        urllib.request.urlopen(urllib.request.Request(NV_URL, headers={"Authorization": "Bearer " + nv}), timeout=BILD_TIMEOUT)
    except Exception as e:
        if _tot(e) and e.code in (404, 410):
            _NV_AUS = True
            print(f"  Bildquelle NVIDIA tot (HTTP {e.code}) -> fuer diesen Lauf aus")
EL_RESERVE = 6000            # so viele Zeichen bleiben immer fuer Try-AI-Hauptfolgen uebrig
EL_MODELL = "eleven_turbo_v2_5"


def _el_key():
    from auto import env_key
    return env_key("ELEVENLABS_API_KEY")


def el_rest():
    try:
        r = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription",
                                   headers={"xi-api-key": _el_key(), "User-Agent": "Mozilla/5.0"})
        s = json.load(urllib.request.urlopen(r, timeout=30))
        return s["character_limit"] - s["character_count"]
    except Exception as e:
        print(f"  ElevenLabs-Abo nicht lesbar: {e}")
        return 0


def stimme(text, cfg, mp3, fallback):
    """ElevenLabs wenn genug Guthaben, sonst Edge-TTS. Liefert [(start, ende, wort)]."""
    vid = cfg.get("el_voice")
    if vid and _el_key() and el_rest() - len(text) > EL_RESERVE:
        try:
            body = json.dumps({"text": text, "model_id": cfg.get("el_modell", EL_MODELL),
                               "voice_settings": {"stability": cfg.get("el_stability", 0.4), "similarity_boost": 0.8,
                                                  "style": cfg.get("el_style", 0.35), "use_speaker_boost": True,
                                                  "speed": cfg.get("el_speed", 1.0)}}).encode()
            r = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                body, {"xi-api-key": _el_key(), "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            j = json.load(urllib.request.urlopen(r, timeout=180))
            pathlib.Path(mp3).write_bytes(base64.b64decode(j["audio_base64"]))
            al = j["alignment"]
            woerter, cur = [], None
            for c, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
                if c.isspace():
                    if cur: woerter.append(tuple(cur)); cur = None
                    continue
                if cur is None: cur = [s, e, c]
                else: cur[1], cur[2] = e, cur[2] + c
            if cur: woerter.append(tuple(cur))
            print(f"  Stimme: ElevenLabs ({len(text)} Zeichen)")
            return woerter, "elevenlabs"
        except Exception as e:
            print(f"  ElevenLabs-Fehler, nehme Edge-TTS: {e}")
    else:
        print("  Stimme: Edge-TTS (ElevenLabs-Budget geschuetzt oder keine Stimme gesetzt)")
    return fallback(), "edge"


def bildprompts(d, cfg, llm, system):
    """FreeLLMAPI entwirft fuer jede Zeile ein Bild (passend zum Inhalt, einheitlicher Stil)."""
    stil = cfg.get("bildstil", "cinematic, dramatic lighting, high detail")
    prompt = ("For each spoken line of this TikTok video, write one image prompt that shows exactly what the line is about. "
              f"Same visual style for all images: {stil}. Vertical 9:16 composition, main subject in the center, "
              "no text, no letters, no logos, no real living people, no gore. Max 35 words each. Be accurate to the place and era of the story (e.g. 1908 Siberia = taiga forest, no modern buildings, no cars) and repeat the key setting words in every prompt so the images stay consistent.\n\nLines:\n"
              + "\n".join(f"{i+1}. {z}" for i, z in enumerate(d["zeilen"]))
              + f'\n\nReturn ONLY a JSON array with exactly {len(d["zeilen"])} strings.')
    for _ in range(2):
        try:
            arr = json.loads(re.search(r"\[.*\]", llm(prompt, system=system), re.S).group(0))
            arr = [str(x) for x in arr]
            if len(arr) >= len(d["zeilen"]):
                return arr[:len(d["zeilen"])]
        except Exception as e:
            print(f"  Bildprompts-Fehler: {e}")
    return [f"{stil}, {z}" for z in d["zeilen"]]


def _nvidia(prompt, ziel, key):
    """FLUX.1-schnell ueber NVIDIA NIM (kostenlos mit Developer-Key)."""
    body = {"prompt": prompt[:900], "width": 768, "height": 1344, "steps": 4}
    ende = time.time() + BILD_TIMEOUT
    for v in range(5):
        rest = ende - time.time()
        if rest <= 1:
            print(f"  NVIDIA-Bild: {BILD_TIMEOUT} s erreicht -> naechste Quelle")
            return False
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(
                NV_URL, json.dumps(body).encode(),
                {"Authorization": "Bearer " + key, "Content-Type": "application/json", "Accept": "application/json"}), timeout=rest))
            a = (r.get("artifacts") or [{}])[0]
            if a.get("finishReason") not in (None, "SUCCESS"):
                print(f"  NVIDIA-Bild gefiltert: {a.get('finishReason')}")
                if v >= 4:
                    return False
                if v < 2:
                    continue   # Filter schlaegt zufaellig an: gleicher Prompt, neuer Wurf
                weich = re.sub(r"\b(dead|death|corpses?|bod(y|ies)|blood\w*|kill\w*|murder\w*|gore|wounds?|victims?|"
                               r"skulls?|skeletons?|graves?|exhum\w*)\b", "", prompt, flags=re.I)
                body["prompt"] = ("historical documentary illustration, atmospheric, no people visible, " + weich)[:900]
                continue
            data = base64.b64decode(a.get("base64", ""))
            if len(data) > 15000:
                ziel.write_bytes(data); return True
        except Exception as e:
            print(f"  NVIDIA-Bild Versuch {v+1}: {e}")
            if _tot(e):
                global _NV_AUS
                _NV_AUS = True
                print("  NVIDIA-Bildmodell nicht verfuegbar -> fuer diesen Lauf aus")
                return False
            pause = 2 * (v + 1)
            if time.time() + pause >= ende:
                return False
            time.sleep(pause)
    return False


def bilder_laden(prompts, ordner, seed0):
    from auto import env_key
    token = env_key("POLLINATIONS_TOKEN")
    nv = env_key("NVIDIA_API_KEY")
    quellen_pruefen()
    pfade = []
    for i, p in enumerate(prompts):
        if nv and not _NV_AUS and _nvidia(p, ordner / f"bild{i:02d}.jpg", nv):
            pfade.append(ordner / f"bild{i:02d}.jpg"); continue
        global _LETZTE
        warte = (16 if not token else 2) - (time.time() - _LETZTE)
        if warte > 0:
            time.sleep(warte)   # globales Tempolimit (anonym: sonst HTTP 402)
        ziel = ordner / f"bild{i:02d}.jpg"
        global _POLL_LEER
        ende = time.time() + BILD_TIMEOUT
        for v in range(0 if _POLL_LEER else 4):
            if ende - time.time() <= 1:
                print(f"  Bild {i+1}: {BILD_TIMEOUT} s erreicht -> Notfall-Bild")
                break
            modell = "zimage" if v < 2 else "flux"
            if token:
                url = (f"https://gen.pollinations.ai/image/{urllib.parse.quote(p)}?model={modell}"
                       f"&width=1080&height=1920&nologo=true&seed={seed0 + i + v}")
                kopf = {"User-Agent": "auto-shorts/1.0", "Authorization": "Bearer " + token}
            else:
                url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(p)
                       + f"?width=1080&height=1920&nologo=true&seed={seed0 + i}")
                kopf = {"User-Agent": "Mozilla/5.0"}
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=kopf), timeout=max(1, ende - time.time())).read()
                if len(data) > 15000:
                    ziel.write_bytes(data); break
                print(f"  Bild {i+1}: Antwort zu klein ({len(data)} B): {data[:120]!r}")
            except Exception as e:
                print(f"  Bild {i+1} Versuch {v+1}: {e}")
                if _tot(e) or "402" in str(e):
                    _POLL_LEER = True   # Guthaben leer / kein Zugang: in diesem Lauf nicht mehr versuchen
                    print("  Pollinations tot (kein Guthaben/Zugang) -> fuer diesen Lauf aus")
                    break
            finally:
                _LETZTE = time.time()
            pause = 3 * (v + 1)
            if time.time() + pause >= ende:
                break
            time.sleep(pause)
        if not ziel.exists():
            if pfade:
                ziel.write_bytes(pfade[-1].read_bytes())   # Notfall: vorheriges Bild wiederverwenden
            else:
                raise RuntimeError("kein Bild ladbar")
        pfade.append(ziel)
    print(f"  Bilder: {len(pfade)} geladen")
    return pfade


def rendern(ordner, bilder, zeilen, woerter, dauer):
    """Pro Zeile ein Bild, Schnitt genau wenn die Zeile beginnt; langsame Fahrt, abgedunkelt, Untertitel."""
    starts, idx = [], 0
    for z in zeilen:
        starts.append(woerter[min(idx, len(woerter) - 1)][0] if idx < len(woerter) else dauer)
        idx += len(z.split())
    starts[0] = 0.0
    grenzen = starts + [dauer]
    args, filt = ["ffmpeg", "-y", "-loglevel", "error"], []
    for i, b in enumerate(bilder):
        D = max(grenzen[i + 1] - grenzen[i], 0.5)
        args += ["-loop", "1", "-t", f"{D:.3f}", "-i", str(b)]
        y = f"(ih-oh)*(t/{D:.3f})" if i % 2 == 0 else f"(ih-oh)*(1-t/{D:.3f})"
        filt.append(f"[{i}:v]scale=1188:2112:force_original_aspect_ratio=increase,crop=1188:2112,"
                    f"crop=1080:1920:x='(iw-ow)/2':y='{y}',setsar=1,fps=30,format=yuv420p[v{i}]")
    n = len(bilder)
    filt.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
    filt.append("[cat]drawbox=x=0:y=0:w=iw:h=ih:color=black@0.28:t=fill,ass=sub.ass,format=yuv420p[out]")
    args += ["-i", "voice.mp3", "-filter_complex", ";".join(filt), "-map", "[out]", "-map", f"{n}:a",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-b:a", "160k",
             "-t", f"{dauer:.2f}", "-shortest", "video.mp4"]
    r = subprocess.run(args, cwd=ordner, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError("ffmpeg: " + r.stderr[-500:])
