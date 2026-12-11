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
            txt = r["candidates"][0]["content"]["parts"][0]["text"]
            LETZTES_MODELL[0] = modell
            return txt
        except Exception as e:
            LETZTER_FEHLER[0] = f"Gemini {modell}: {str(e)[:80]}"
            print(f"    Gemini {modell}: {str(e)[:80]}")
    return None


def _freellm(text, b64):
    LETZTES_MODELL[0] = "gemini-robotics-er-2-preview"
    body = json.dumps({"model": "gemini-robotics-er-2-preview", "messages": [{"role": "user", "content": [
        {"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}).encode()
    req = urllib.request.Request(auto.FREELLM_URL, body, {"Authorization": "Bearer " + (auto.env_key("FREELLMAPI_KEY") or ""),
                                                           "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=150))["choices"][0]["message"]["content"]


def _pollinations(text, b64):
    LETZTES_MODELL[0] = "openai"
    k = auto.env_key("POLLINATIONS_TOKEN")
    if not k:
        return None
    body = json.dumps({"model": "openai", "messages": [{"role": "user", "content": [
        {"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}]}]}).encode()
    req = urllib.request.Request("https://gen.pollinations.ai/v1/chat/completions", body,
                                 {"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "auto-shorts/1.0"})
    return json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]


# ------------------------------------------------------------------ S1: Sperre >= Mindestnote
LETZTER_FEHLER = [None]   # S1: letzter Kritiker-Fehler (z. B. 429) fuer die Kalibrierung
LETZTES_MODELL = [None]   # welches Modell zuletzt als Video-Kritiker geantwortet hat


def umbau_schleife(ordner, krit, neu_bauen, zielnote, runden=4, minuten=45):
    """S1: Autor <-> Kritiker, bis die Note >= zielnote ist. Hoechstens `runden` Kritiker-Runden (Runde 1 = erster Schnitt)
    oder `minuten` Minuten. krit() -> Urteil-dict oder None; neu_bauen(probleme) baut ordner/video.mp4 neu (Autor bekommt die Kritik).
    Die beste Fassung bleibt als video.mp4 liegen. Liefert (bestes Urteil, Protokoll je Runde).
    Kritiker beim ERSTEN Schnitt nicht erreichbar -> RuntimeError (Slot-Fehler, nie still auslassen)."""
    import shutil, time
    start = time.time()
    urteil = krit()
    if not urteil or urteil.get("note") is None:
        raise RuntimeError("Video-Kritiker nicht erreichbar oder ohne Note -> Slot-Fehler")
    note = float(urteil["note"])
    protokoll = [{"runde": 1, "note": note, "kritiker": LETZTES_MODELL[0], "sek": round(time.time() - start)}]
    bestes, beste_runde = urteil, 1
    shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
    sichern = lambda: (ordner / "video_kritik.json").exists() and shutil.copy(ordner / "video_kritik.json", ordner / "video_kritik_best.json")
    sichern()
    for runde in range(2, runden + 1):
        if float(bestes["note"]) >= zielnote:
            break
        if time.time() - start > minuten * 60:
            print(f"  Umbau-Schleife: {minuten} Min. erreicht bei Note {bestes['note']}")
            break
        probleme = "; ".join(str(x) for x in (bestes.get("probleme") or [])[:4]) or "make it more varied and readable"
        import os
        print(f"  Note {bestes['note']} < {zielnote} -> Umbau Runde {runde}/{runden}"
              + ("" if os.environ.get("GITHUB_ACTIONS") == "true" else f": {probleme[:120]}"))   # keine Kritik-Texte in oeffentliche Logs
        try:
            neu_bauen(probleme)
        except Exception as e:
            print(f"  Umbau Runde {runde} fehlgeschlagen: {str(e)[:150]}")
            protokoll.append({"runde": runde, "note": None, "fehler": str(e)[:150], "sek": round(time.time() - start)})
            continue
        try:
            u2 = krit()
        except Exception as e:   # Review 12.12.: ffmpeg/ffprobe-Fehler duerfen die beste Fassung nicht verlieren
            print(f"  Kritiker Runde {runde} fehlgeschlagen: {str(e)[:120]}")
            u2 = None
        n2 = u2.get("note") if u2 else None
        protokoll.append({"runde": runde, "note": float(n2) if n2 is not None else None, "kritiker": LETZTES_MODELL[0],
                          "sek": round(time.time() - start)})
        if n2 is not None and float(n2) > float(bestes["note"]):
            bestes, beste_runde = u2, runde
            shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
            sichern()
        elif n2 is None:
            print("  Kritiker im Umbau nicht erreichbar -> beste bewertete Fassung bleibt, Schleife endet")
            break
    shutil.copy(ordner / "video_best.mp4", ordner / "video.mp4")
    if (ordner / "video_kritik_best.json").exists():   # Kritik-Datei passt zur gewaehlten Fassung
        shutil.copy(ordner / "video_kritik_best.json", ordner / "video_kritik.json")
    for r in protokoll:
        r["beste"] = r["runde"] == beste_runde
    import os
    if os.environ.get("GITHUB_ACTIONS") != "true":   # oeffentliche Logs: keine Noten
        print(f"  Umbau-Schleife: Noten je Runde {[r.get('note') for r in protokoll]}, {round(time.time() - start)} s")
    return bestes, protokoll


def sperre_pruefen(ordner, note, mindestnote, aktiv=False):
    """S1: Note < Mindestnote (oder keine Note) -> Datei SPERREN, Video wird nicht gepostet. Liefert True, wenn gesperrt.
    Nico 12.12.: Die Sperre greift nur mit nischen.json "noten_sperre_aktiv": true - erst wenn die Kalibrierung Top und Flop
    um >= 1,5 Punkte trennt. Bis dahin waehlt die Note nur die beste Fassung; Tore sind die harten Code-Sperren."""
    try:
        ok = note is not None and float(note) >= float(mindestnote)
    except (TypeError, ValueError):
        ok = False
    if not ok and not aktiv:
        print(f"  Note {note} < {mindestnote}, Noten-Sperre AUS (Kalibrierung trennt noch nicht) -> nur harte Sperren entscheiden")
        (ordner / "NOTE_UNTER_MINDEST").write_text(f"Note {note} von {mindestnote} (Sperre aus)\n", encoding="utf-8")
        return False
    if not ok:
        print(f"  SPERREN: Note {note} < {mindestnote} -> Video wird nicht gepostet")
        (ordner / "SPERREN").write_text(f"Note {note} von {mindestnote} nicht erreicht\n", encoding="utf-8")
    return not ok
