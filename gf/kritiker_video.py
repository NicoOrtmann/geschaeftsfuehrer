"""Video-Kritiker mit Augen: sieht das fertige Video als Bildraster (Pollinations-Vision mit Nicos Key),
benennt Schnitte, die nicht passen (falsche Epoche, modernes Zeug, Text/Wasserzeichen, Bild passt nicht zum Satz),
und gibt eine Gesamtnote. team.py ersetzt die schlechten Bilder und rendert einmal neu."""
import base64, json, os, subprocess, urllib.request, pathlib
import auto, gehirn, noten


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
        if modell in auto.GENUTZTE_MODELLE:
            continue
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


def _rang(u):
    """Beste Fassung: erst ohne harte Sperre, dann weniger Verstoesse, dann hoehere Note."""
    note = u.get("note")   # ohne Note (Kritiker weg) zählt nur die Messung
    return (-len(u.get("harte_sperren") or []), -1.0 if note is None else float(note))


def umbau_schleife(ordner, krit, neu_bauen, zielnote, runden=4, minuten=45, sperren=None, note_pflicht=True):
    """S1: Autor <-> Kritiker, bis die Note >= zielnote ist. Hoechstens `runden` Kritiker-Runden (Runde 1 = erster Schnitt)
    oder `minuten` Minuten. krit() -> Urteil-dict oder None; neu_bauen(probleme) baut ordner/video.mp4 neu (Autor bekommt die Kritik).
    Die beste Fassung bleibt als video.mp4 liegen. Liefert (bestes Urteil, Protokoll je Runde).
    Kritiker beim ERSTEN Schnitt nicht erreichbar -> RuntimeError (Slot-Fehler, nie still auslassen), aber nur mit
    note_pflicht. Ohne (31.12.) gibt es Note None und die Messung per Code, damit die harten Sperren weiter greifen.
    Nico 12.12.: sperren(urteil) -> [{code, text}] = harte Code-Sperren. Solange eine greift, wird umgebaut - mit GENAU diesen
    Fehlern als Auftrag, auch wenn die Note reicht. Bleibt nach `runden` eine Sperre: urteil["harte_sperren"] (Slot auslassen).
    Code 'laenge' ist per Bild-Umbau nicht behebbar -> sofort Ende."""
    import shutil, time
    start = time.time()

    def bewerten():
        u = krit()
        if u and u.get("note") is not None:
            return u
        if note_pflicht:
            return None
        import kritiker_check
        print("  Video-Kritiker ohne Note, Noten-Sperre aus -> nur Code-Messung")
        return {"note": None, "probleme": [], "messung": kritiker_check.messen(ordner / "video.mp4")}

    zahl = lambda n: None if n is None else float(n)
    urteil = bewerten()
    if not urteil:
        raise RuntimeError("Video-Kritiker nicht erreichbar oder ohne Note -> Slot-Fehler")
    note = zahl(urteil["note"])
    pruef = (lambda u: (sperren(u) if sperren else []))
    urteil["harte_sperren"] = pruef(urteil)
    protokoll = [{"runde": 1, "note": note, "kritiker": LETZTES_MODELL[0], "sek": round(time.time() - start),
                  "sperren": [v["code"] for v in urteil["harte_sperren"]]}]
    bestes, beste_runde = urteil, 1
    shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
    sichern = lambda: (ordner / "video_kritik.json").exists() and shutil.copy(ordner / "video_kritik.json", ordner / "video_kritik_best.json")
    sichern()
    for runde in range(2, runden + 1):
        harte = bestes.get("harte_sperren") or []
        if not harte and (bestes["note"] is None or float(bestes["note"]) >= zielnote):
            break
        if any(v["code"] == "laenge" for v in harte):
            print("  Harte Sperre Laenge: per Bild-Umbau nicht behebbar -> keine weiteren Runden")
            break
        if time.time() - start > minuten * 60:
            print(f"  Umbau-Schleife: {minuten} Min. erreicht bei Note {bestes['note']}")
            break
        probleme = ("HARD RULE VIOLATED, fix exactly this: " + "; ".join(v["text"] for v in harte)) if harte else \
            ("; ".join(str(x) for x in (bestes.get("probleme") or [])[:4]) or "make it more varied and readable")
        import os
        print((f"  Harte Sperre {[v['code'] for v in harte]}" if harte else f"  Note {bestes['note']} < {zielnote}") + f" -> Umbau Runde {runde}/{runden}"
              + ("" if os.environ.get("GITHUB_ACTIONS") == "true" else f": {probleme[:120]}"))   # keine Kritik-Texte in oeffentliche Logs
        try:
            neu_bauen(probleme)
        except Exception as e:
            print(f"  Umbau Runde {runde} fehlgeschlagen: {str(e)[:150]}")
            protokoll.append({"runde": runde, "note": None, "fehler": str(e)[:150], "sek": round(time.time() - start)})
            continue
        try:
            u2 = bewerten()
        except Exception as e:   # Review 12.12.: ffmpeg/ffprobe-Fehler duerfen die beste Fassung nicht verlieren
            print(f"  Kritiker Runde {runde} fehlgeschlagen: {str(e)[:120]}")
            u2 = None
        n2 = u2.get("note") if u2 else None
        if u2:
            u2["harte_sperren"] = pruef(u2)
        protokoll.append({"runde": runde, "note": zahl(n2), "kritiker": LETZTES_MODELL[0],
                          "sek": round(time.time() - start), "sperren": [v["code"] for v in (u2 or {}).get("harte_sperren") or []]})
        if u2 and _rang(u2) > _rang(bestes):
            bestes, beste_runde = u2, runde
            shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
            sichern()
        if n2 is None and (not u2 or not bestes.get("harte_sperren")):
            print("  Kritiker im Umbau nicht erreichbar -> beste Fassung bleibt, Schleife endet")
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


def sperre_pruefen(ordner, note, mindestnote, aktiv=False, harte=None):
    """S1: Note < Mindestnote (oder keine Note) -> Datei SPERREN, Video wird nicht gepostet. Liefert True, wenn gesperrt.
    Nico 12.12.: Die Sperre greift nur mit nischen.json "noten_sperre_aktiv": true - erst wenn die Kalibrierung Top und Flop
    um >= 1,5 Punkte trennt. Bis dahin waehlt die Note nur die beste Fassung; Tore sind die harten Code-Sperren (`harte`,
    aus umbau_schleife) - die sperren IMMER, unabhaengig vom Schalter."""
    if harte:
        grund = "harte Sperre nach Umbau-Runden: " + "; ".join(v["text"] for v in harte)
        print(f"  SPERREN: {grund}" if os.environ.get("GITHUB_ACTIONS") != "true" else "  SPERREN: harte Sperre")
        (ordner / "SPERREN").write_text(grund + "\n", encoding="utf-8")
        return True
    ok = noten.genuegt(note, {"mindestnote": mindestnote})
    if not ok and not aktiv:
        if os.environ.get("GITHUB_ACTIONS") != "true":   # oeffentliche Logs: keine Noten
            print(f"  Note {note} < {mindestnote}, Noten-Sperre AUS (Kalibrierung trennt noch nicht) -> nur harte Sperren entscheiden")
        (ordner / "NOTE_UNTER_MINDEST").write_text(f"Note {note} von {mindestnote} (Sperre aus)\n", encoding="utf-8")
        return False
    if not ok:
        print(f"  SPERREN: Note {note} < {mindestnote} -> Video wird nicht gepostet" if os.environ.get("GITHUB_ACTIONS") != "true" else "  SPERREN: Note zu niedrig")
        (ordner / "SPERREN").write_text(f"Note {note} von {mindestnote} nicht erreicht\n", encoding="utf-8")
    return not ok
