"""Video-Kritiker mit Augen: sieht das fertige Video als Bildraster (Pollinations-Vision mit Nicos Key),
benennt Schnitte, die nicht passen (falsche Epoche, modernes Zeug, Text/Wasserzeichen, Bild passt nicht zum Satz),
und gibt eine Gesamtnote. team.py ersetzt die schlechten Bilder und rendert einmal neu."""
import base64, json, subprocess, urllib.request, pathlib
import auto, gehirn


def raster(ordner, schnitte):
    """Ein Standbild pro Schnitt (Mitte), nummeriert, als Raster 6 Spalten."""
    bilder = []
    for i, (_, s, e) in enumerate(schnitte):
        z = ordner / f"_k{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{(s + e) / 2:.2f}", "-i", "video.mp4", "-frames:v", "1",
                        "-vf", "scale=270:480",
                        str(z)], cwd=ordner, capture_output=True)
        bilder.append(z)
    n = len(bilder)
    spalten = min(6, n)
    zeilen = (n + spalten - 1) // spalten
    args = ["ffmpeg", "-y", "-loglevel", "error"]
    for b in bilder:
        args += ["-i", str(b)]
    leer = spalten * zeilen - n
    filt = "".join(f"[{i}]" for i in range(n))
    if leer:
        args += ["-f", "lavfi", "-i", "color=black:s=270x480"]
        filt += "".join(f"[{n}]" for _ in range(leer))
    layout = "|".join(f"{(j % spalten) * 270}_{(j // spalten) * 480}" for j in range(spalten * zeilen))
    args += ["-filter_complex", filt + f"xstack=inputs={spalten * zeilen}:layout={layout}", "-frames:v", "1", str(ordner / "_raster.jpg")]
    subprocess.run(args, capture_output=True)
    for b in bilder:
        b.unlink(missing_ok=True)
    return ordner / "_raster.jpg"


def pruefen(ordner, schnitte, satz_je_schnitt, thema):
    r = raster(ordner, schnitte)
    if not r.exists():
        return None
    b64 = base64.b64encode(r.read_bytes()).decode()
    text = ("You are a strict TikTok video critic. The grid shows one frame per cut, numbered from 0, read left to right, row by row (6 per row). "
            f"Video topic: {thema}. What is said during each cut:\n"
            + "\n".join(f"{i}: {s}" for i, s in enumerate(satz_je_schnitt))
            + "\n\nFor each cut decide: does the image fit the sentence and the era/place, is it free of modern objects, "
              "text, watermarks, distorted faces or AI glitches, and is it visually strong? "
              'Return ONLY JSON: {"note": 1-10 for the whole video, "schlecht": [cut numbers to replace], '
              '"gruende": {"<nr>": "why"}, "neue_prompts": {"<nr>": "better image prompt for this cut"}}')
    for name, frag in (("Gemini", _gemini), ("FreeLLM", _freellm), ("Pollinations", _pollinations)):
        try:
            txt = frag(text, b64)
            if not txt:
                continue
            urteil = gehirn._json(txt, key="note")
            (ordner / "video_kritik.json").write_text(json.dumps(urteil, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"  Video-Kritiker ({name}): Note {urteil.get('note')}")
            return urteil
        except Exception as e:
            print(f"  Video-Kritiker {name} ausgefallen: {str(e)[:120]}")
    return None


def _gemini(text, b64):
    k = auto.env_key("GEMINI_API_KEY")
    if not k:
        return None
    for modell in ("gemini-flash-lite-latest", "gemini-flash-latest"):
        try:
            body = json.dumps({"contents": [{"parts": [{"text": text}, {"inline_data": {"mime_type": "image/jpeg", "data": b64}}]}],
                               "generationConfig": {"responseMimeType": "application/json"}}).encode()
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modell}:generateContent?key={k}",
                                         body, {"Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=120))
            return r["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            print(f"    Gemini {modell}: {str(e)[:80]}")
    return None


def _freellm(text, b64):
    body = json.dumps({"model": "gemini-robotics-er-2-preview", "messages": [{"role": "user", "content": [
        {"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}).encode()
    req = urllib.request.Request(auto.FREELLM_URL, body, {"Authorization": "Bearer " + (auto.env_key("FREELLMAPI_KEY") or ""),
                                                           "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=150))["choices"][0]["message"]["content"]


def _pollinations(text, b64):
    k = auto.env_key("POLLINATIONS_TOKEN")
    if not k:
        return None
    body = json.dumps({"model": "openai", "messages": [{"role": "user", "content": [
        {"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}).encode()
    req = urllib.request.Request("https://gen.pollinations.ai/v1/chat/completions", body,
                                 {"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "auto-shorts/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
