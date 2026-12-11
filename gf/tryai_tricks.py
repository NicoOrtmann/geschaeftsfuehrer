"""Try-AI-Abteilung (Nische ai-tricks): EIN praktischer KI-Trick, echt ausgefuehrt.
Ideen-Chef -> beide Prompts laufen wirklich ueber FreeLLM -> Autor (sieht die echten Antworten) -> Kritiker (+1 Ueberarbeitung)
-> Ehrlichkeits-Pruefer -> ElevenLabs (Noah) -> Remotion-Vorlage TryTricks -> Video-Kritiker auf Bildraster."""
import datetime, json, pathlib, re, shutil, subprocess
import auto, gehirn, kritiker_video, stimmen

STUDIO = pathlib.Path(__file__).parent.parent / "studio"
STARK = "gpt-oss-120b"
ARTEN = ("hook", "chat_schlecht", "chat_gut", "prompt", "vergleich", "schritte", "wort", "zahl")
HYPE = re.compile(r"\b(game[- ]?changer|unlock|revolutionar\w*|mind[- ]?blow\w*|insane|secret hack)\b", re.I)


STILE = {"palette": ["sunset", "ocean", "lime", "neon", "candy"], "hook": ["stapel", "zoom", "split", "tippen"],
         "uebergang": ["wischer", "zoom", "flip", "pixel"], "chat": ["dunkel", "hell", "terminal"], "muster": ["gitter", "punkte", "streifen", "kreise"],
         "erzaehlung": ["klassisch", "ergebnis_zuerst", "mythos"]}
STIL_VERLAUF = pathlib.Path(__file__).parent / "tryai_stile.json"
ERZAEHLUNG = {
    "klassisch": "Order: hook -> the normal prompt and its weak answer -> the trick -> the better answer -> how to copy it -> question.",
    "ergebnis_zuerst": "Order: open with the impressive RESULT of the trick (show chat_gut early), then reveal how bad the normal prompt was, "
                       "then the exact trick to copy, then the question.",
    "mythos": "Order: start with what most people wrongly believe about prompting this task (a myth), prove it with the normal answer, "
              "then bust the myth with the trick and its answer, then the question.",
}


def stil_waehlen(behalten=None):
    """Jedes Video anders: pro Merkmal nichts, was in den letzten 3 Videos schon dran war (Nico 08.12.).
    Unter den freien Werten gewinnen die mit besseren echten Zahlen (lernen.py -> gewinner.json) oefter."""
    import random
    verlauf = json.loads(STIL_VERLAUF.read_text(encoding="utf-8")) if STIL_VERLAUF.exists() else []
    try:
        wertung = json.loads((pathlib.Path(__file__).parent / "gewinner.json").read_text(encoding="utf-8"))["ai-tricks"]["stil"]
    except Exception:
        wertung = {}
    stil = dict(behalten or {})
    for k, werte in STILE.items():
        if k in stil:
            continue
        zuletzt = [v.get(k) for v in verlauf[-3:]]
        frei = [w for w in werte if w not in zuletzt] or werte
        bek = wertung.get(k) or {}
        mittel = (sum(bek.values()) / len(bek)) if bek else 1.0
        gewicht = [max(bek.get(w, mittel), 0.01) ** 2 for w in frei]
        stil[k] = random.choices(frei, weights=gewicht)[0]
    verlauf = (verlauf + [stil])[-20:]
    STIL_VERLAUF.write_text(json.dumps(verlauf, indent=1), encoding="utf-8")
    print(f"  Stil: {stil}")
    return stil


def _ruf(rolle, prompt, nische, cfg, key, model=STARK):
    import team
    return team.ruf(rolle, prompt, nische, cfg, model=model, key=key, mit_skills=True)


def _kurz(txt, n):
    txt = re.sub(r"[*#`>_]+", "", txt or "")
    txt = re.sub(r"^\s*[-â€¢]\s*", "", txt, flags=re.M)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) <= n:
        return txt
    cut = txt[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + " â€¦"


DE = ("\nLANGUAGE: write every text field in natural, casual GERMAN (informal 'du'). The prompts are German prompts a German "
      "teenager would really type into ChatGPT.\n")


def _de(cfg):
    return DE if cfg.get("sprache") == "de" else ""


def konzept(thema, nische, cfg):
    for v in range(3):
        r = _ruf("Ideen-Chef",
                 "You run 'Try AI', a TikTok channel that shows ONE practical AI-chatbot trick per video that a beginner can copy today.\n" + _de(cfg) +
                 f"Topic idea: {thema}\n"
                 "Design a small real experiment: an everyday task viewers relate to, the NORMAL lazy prompt people usually type, and the "
                 "SAME task with the trick applied. The trick must work with any chatbot. No claims about model versions, prices or features.\n"
                 "The task MUST be a pure TEXT task (writing, planning, learning, explaining, deciding, summarizing, practicing), because we run "
                 "both prompts live in a text chatbot and show the real answers. NO image, video, audio, file or web-browsing tasks. "
                 "The trick must visibly change the answer (more specific, more personal, better structured, more honest).\n"
                 "The task must be SELF-CONTAINED: everything the AI needs is inside the prompt. Never refer to a file, PDF, document, "
                 "photo, link, 'this text' or 'my notes' that is not pasted in the prompt.\n"
                 'Return ONLY JSON: {"titel": "max 50 chars", "prompt_schlecht": "max 90 chars", '
                 '"prompt_gut": "max 170 chars, the same task WITH the trick", "trick": "the exact words of prompt_gut that ARE the trick", '
                 '"schritte": ["3 steps, max 5 words each"], "hook": ["2-3 short lines, max 14 characters each, max 5 words total; the last line is the punch"]}',
                 nische, cfg, key="prompt_gut")
        ok = (r.get("prompt_gut") and r.get("prompt_schlecht") and r.get("trick")
              and str(r["trick"]).lower() in str(r["prompt_gut"]).lower() and len(r["prompt_gut"]) <= 220
              and isinstance(r.get("hook"), list) and 2 <= len(r["hook"]) <= 4)
        if ok:
            r["hook"] = [str(h).strip()[:16] for h in r["hook"]][:3]
            r["schritte"] = [str(s).strip()[:34] for s in (r.get("schritte") or [])][:3]
            return r
        print(f"  Ideen-Chef: Konzept unbrauchbar (Versuch {v + 1})")
    raise RuntimeError("kein brauchbares Trick-Konzept")


def ausfuehren(k):
    """Beide Prompts wirklich ausfuehren - das Video zeigt nur echte Antworten."""
    a = auto.llm(k["prompt_schlecht"], model="auto")
    b = auto.llm(k["prompt_gut"], model="auto")
    print(f"  Experiment: normale Antwort {len(a)} Zeichen, Trick-Antwort {len(b)} Zeichen")
    return a.strip(), b.strip()


def _autor(k, a, b, nische, cfg, kritik="", erzaehlung="klassisch"):
    return _ruf("Autor",
                "Write the voiceover for a 25-35 second TikTok on 'Try AI'. Host: friendly, curious, honest, talks like a friend.\n" + _de(cfg) +
                f"NORMAL PROMPT: {k['prompt_schlecht']}\nITS REAL ANSWER: {_kurz(a, 900)}\n\n"
                f"TRICK PROMPT: {k['prompt_gut']}\nITS REAL ANSWER: {_kurz(b, 900)}\n\nTHE TRICK: {k['trick']}\n\n"
                "Rules: 7 to 10 spoken lines, 65 to 90 words in total. Line 1 = hook, max 8 words, spoken in under 2.5 seconds: state the "
                "surprising RESULT, a bold concrete claim or a WARNING (proven patterns from breakout German AI TikToks: 'Sag das NIEMALS zu ChatGPT', "
                "'Diese eine Zeile macht ChatGPT zehnmal besser', 'Hoer auf, so zu fragen'). Never open with a topic label like 'Der Unterschied zwischen...', 'Heute zeige ich', 'So nutzt du'. No greeting, no "
                "'hold on', no 'wait for it', no vague teaser. "
                "Describe the two answers ONLY as they really are (you can read them above). Plain spoken language, no hype words. "
                "The last line is a question viewers answer with A or B.\n"
                + ERZAEHLUNG.get(erzaehlung, "") + "\n"
                "For EACH line pick the visual 'art': 'hook' (only line 1), 'chat_schlecht' (normal prompt is typed, real answer appears), "
                "'chat_gut' (trick prompt + real answer), 'prompt' (the trick prompt to copy, trick highlighted), 'vergleich' (both answers), "
                "'schritte' (the 3 steps), 'wort' (2-3 words copied exactly from that line slam on screen, max once, field 'worte'), "
                "'zahl' (only if the line contains a number, field 'zahl' + 'zahlKlein').\n"
                "Optional per line: 'sticker': [max 14 chars, max 18 chars] when a new section starts (like [\"BEFORE:\", \"NORMAL PROMPT\"] or in German [\"VORHER:\", \"NORMALER PROMPT\"]), "
                "'stempel': max 2 words on max 2 lines (like 'MEH' or 'WAY BETTER', German: 'NAJA' or 'VIEL BESSER'), 'robo': 'meh'|'froh'|'wow' on max 3 lines, "
                "'hl': 1-2 key words copied from the line.\n"
                + (f"\nFIX THIS FEEDBACK FROM THE CRITIC: {kritik}\n" if kritik else "")
                + '\nReturn ONLY JSON: {"zeilen": ["..."], "beats": [{"art": "hook", "hl": []}], '
                  '"hook_text": ["2-3 screen lines, max 14 characters each, the SAME message as spoken line 1, the punch word last"], '
                  '"cta": {"frage": "max 6 words", "a": "max 3 words", "b": "max 3 words"}, "caption": "max 120 chars, no hashtags"}',
                nische, cfg, key="zeilen")


def _gueltig(d):
    z = d.get("zeilen") or []
    wc = sum(len(x.split()) for x in z)
    return 6 <= len(z) <= 11 and 50 <= wc <= 105 and isinstance(d.get("beats"), list)


def skript(k, a, b, nische, cfg, erz="klassisch"):
    d = None
    for v in range(3):
        d = _autor(k, a, b, nische, cfg, erzaehlung=erz)
        if _gueltig(d):
            break
    if not d or not _gueltig(d):
        raise RuntimeError("Autor: ungueltiges Skript")
    r = _ruf("Kritiker",
             "You are a harsh TikTok editor. Score this script 1-10 for: hook strength in the first 2 seconds, clarity for a beginner, "
             "and whether a viewer can copy the trick right away. List the 3 most important concrete fixes.\n\n"
             + "\n".join(d["zeilen"]) + '\nReturn ONLY JSON: {"note": 1-10, "fixes": ["..."]}', nische, cfg, key="note", model="auto:smart")
    try:
        note = float(r.get("note", 0))
    except (TypeError, ValueError):
        note = 0
    print(f"  Kritiker: Note {note}")
    d["_skript_note"] = note
    if note < 8:
        try:   # Ueberarbeitung ist optional - bei LLM-Ausfall gilt die erste gueltige Fassung (Waechter 11.12.)
            neu = _autor(k, a, b, nische, cfg, kritik="; ".join(map(str, r.get("fixes", [])))[:600], erzaehlung=erz)
            if _gueltig(neu):
                d = neu
                d["_skript_note"] = note   # Budget gilt weiter (S1: keine zweite Chance auf ElevenLabs)
        except Exception as e:
            print(f"  Ueberarbeitung uebersprungen: {str(e)[:120]}")
    p = _ruf("Ehrlichkeits-Pruefer",
             "Check this TikTok script against the two REAL answers. Flag any line that describes an answer wrongly, invents a result, "
             "or claims something about AI models, prices or features that may be false.\n"
             f"NORMAL ANSWER: {_kurz(a, 900)}\nTRICK ANSWER: {_kurz(b, 900)}\n\nSCRIPT:\n"
             + "\n".join(f"{i}. {z}" for i, z in enumerate(d["zeilen"]))
             + '\nReturn ONLY JSON: {"probleme": [{"zeile": <nr>, "warum": "..."}]}', nische, cfg, key="probleme", model="auto:smart")
    probleme = [x for x in (p.get("probleme") or []) if isinstance(x, dict)]
    if probleme:
        print(f"  Ehrlichkeits-Pruefer: {len(probleme)} Stelle(n) -> Korrektur")
        neu = _autor(k, a, b, nische, cfg, kritik="These lines describe the answers wrongly, fix them: " + json.dumps(probleme)[:600], erzaehlung=erz)
        if _gueltig(neu):
            d = neu
    d["zeilen"] = [HYPE.sub("", str(z)).replace("  ", " ").strip() for z in d["zeilen"] if str(z).strip()]
    return d


def beats_pruefen(d, k):
    z = d["zeilen"]
    roh = list(d.get("beats") or [])
    while len(roh) < len(z):
        roh.append({})
    beats, n_wort, n_stempel, n_robo = [], 0, 0, 0
    for i, (b, satz) in enumerate(zip(roh, z)):
        b = b if isinstance(b, dict) else {}
        art = str(b.get("art", "")).strip()
        if i == 0:
            art = "hook"
        elif art not in ARTEN or art == "hook":
            art = "chat_gut"
        if art == "wort":
            roh_w = b.get("worte") or []
            if isinstance(roh_w, str):
                roh_w = roh_w.split()
            ws = [str(w).strip() for w in roh_w if len(str(w).strip()) >= 2][:3]
            norm = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower())
            if n_wort or len(ws) < 2 or not all(norm(w) in norm(satz) for w in ws):
                art = "vergleich"
            else:
                b["worte"] = [w.upper() for w in ws]; n_wort += 1
        if art == "zahl":
            m = re.findall(r"\d[\d,]*", str(b.get("zahl", "")))
            if not m or m[0].replace(",", "") not in satz.replace(",", ""):
                art = "vergleich"
        beat = {"art": art, "hl": [h for h in (b.get("hl") or []) if isinstance(h, str)][:2]}
        if art.startswith("chat"):
            beat["art"], beat["seite"] = "chat", "gut" if art == "chat_gut" else "schlecht"
        if art == "wort":
            beat["worte"] = b["worte"]
        if art == "zahl":
            beat["zahl"], beat["zahlKlein"] = str(b.get("zahl"))[:10], str(b.get("zahlKlein") or "")[:22]
        if art == "schritte":
            beat["schritte"] = k.get("schritte") or []
        st = b.get("sticker")
        if isinstance(st, list) and st and i > 0:
            beat["sticker"] = [str(x)[:16] for x in st[:2]]
        if b.get("stempel") and n_stempel < 2 and art.startswith("chat"):
            beat["stempel"] = str(b["stempel"])[:14]; n_stempel += 1
        if b.get("robo") in ("meh", "froh", "wow") and n_robo < 3 and art not in ("wort",):
            beat["robo"] = b["robo"]; n_robo += 1
        beats.append(beat)
    beats[0]["robo"] = "froh"
    # beide Seiten des Experiments muessen vorkommen, die schlechte zuerst
    seiten = [b.get("seite") for b in beats]
    if "schlecht" not in seiten and len(beats) > 2:
        beats[1] = {"art": "chat", "seite": "schlecht", "sticker": ["BEFORE:", "NORMAL PROMPT"], "hl": beats[1].get("hl", [])}
    if "gut" not in [b.get("seite") for b in beats] and len(beats) > 4:
        beats[3] = {"art": "chat", "seite": "gut", "sticker": ["AFTER:", "WITH THE TRICK"], "hl": beats[3].get("hl", [])}
    return beats


def _job_dateien(ordner):
    job = re.sub(r"[^a-z0-9-]", "", ordner.name.lower())[:60]
    ziel = STUDIO / "public" / "jobs" / job
    shutil.rmtree(ziel, ignore_errors=True); ziel.mkdir(parents=True)
    shutil.copy(ordner / "voice.mp3", ziel / "voice.mp3")
    return job, ziel


def _serie(sprache):
    n = len(json.loads(STIL_VERLAUF.read_text(encoding="utf-8"))) if STIL_VERLAUF.exists() else 1
    return (f"KI-TRICK #{n}" if sprache == "de" else f"AI TRICK #{n}")


def render(ordner, k, a, b, d, beats, woerter, grenzen, dauer, stil=None, sprache="en"):
    job, ziel = _job_dateien(ordner)
    S = "sfx_el/tryai/"
    sfx, shakes = [], []
    def ton(t, n, v):
        if (STUDIO / "public" / S / f"{n}.mp3").exists():
            sfx.append({"t": round(max(0, t), 3), "f": S + n + ".mp3", "v": v})
    hl = {re.sub(r"[^a-z0-9]", "", h.lower()) for x in beats for h in x.get("hl", [])}
    pw = [{"s": s, "e": e, "t": w, "hl": re.sub(r"[^a-z0-9]", "", w.lower()) in hl} for s, e, w in woerter]
    out = []
    cta = d.get("cta") if isinstance(d.get("cta"), dict) and all(d["cta"].get(x) for x in ("frage", "a", "b")) else None
    roh = []
    for i, x in enumerate(beats):
        s, e = grenzen[i], grenzen[i + 1]
        if cta and i == len(beats) - 1:
            break
        x = {**x, "s": round(s, 3), "e": round(e, 3)}
        x.pop("hl", None)
        v = roh[-1] if roh else None
        # gleicher Beat zweimal hintereinander -> ein langer Beat (keine neu startende Animation)
        if v and v["art"] == x["art"] and v.get("seite") == x.get("seite") and x["art"] in ("chat", "prompt", "vergleich", "schritte"):
            v["e"] = x["e"]
            for f in ("stempel", "robo"):
                if x.get(f) and not v.get(f):
                    v[f] = x[f]
            continue
        # Wortwand nur kurz, danach der Vergleich (nichts steht laenger als ~2,5 s still)
        if x["art"] == "wort" and e - s > 2.8:
            roh.append({**x, "e": round(s + 2.4, 3)})
            roh.append({"art": "vergleich", "s": round(s + 2.4, 3), "e": round(e, 3)})
            continue
        roh.append(x)
    for x in roh:
        s, e = x["s"], x["e"]
        out.append(x)
        dd = e - s
        if x["art"] == "hook":
            ton(0, "glitch", 0.4)
            for j in range(len(k["hook"])):
                ton(j * 0.2, "boom" if j == 0 else "impact", 0.55 if j == 0 else 0.45); shakes.append(j * 0.2)
        elif x["art"] == "wort":
            for j in range(len(x.get("worte", []))):
                ton(s + j * 0.2, "impact", 0.5); shakes.append(s + j * 0.2)
        elif x["art"] == "chat":
            tipp = min(1.2, dd * 0.4)
            ton(s, "swoosh", 0.35); ton(s + 0.25, "typing", 0.28); ton(s + tipp + 0.25, "ding" if x["seite"] == "gut" else "pop", 0.4)
            if x.get("stempel"):
                ts = s + min(dd - 0.6, 1.4)
                ton(ts, "success" if x["seite"] == "gut" else "wrong", 0.5); shakes.append(ts)
        elif x["art"] == "prompt":
            ton(s, "whoosh", 0.35); ton(s + 0.5, "pop", 0.35)
        elif x["art"] == "vergleich":
            ton(s, "whoosh", 0.35); ton(s + 0.35, "pop", 0.4)
        elif x["art"] == "schritte":
            for j in range(len(x.get("schritte", []))):
                ton(s + 0.1 + j * 0.35, "pop", 0.4)
        elif x["art"] == "zahl":
            ton(s + 0.8, "impact", 0.5); shakes.append(s + 0.8)
        if x.get("sticker") and x["art"] not in ("chat",):
            ton(s, "swoosh", 0.3)
    c = None
    if cta:
        cs = grenzen[len(beats) - 1]
        c = {"s": round(cs, 3), "frage": str(cta["frage"])[:40], "a": str(cta["a"])[:34], "b": str(cta["b"])[:34]}
        ton(cs - 1.8, "riser", 0.4); ton(cs, "boom", 0.55); shakes.append(cs)
    musik = sorted((STUDIO / "public" / "musik_el").glob("tryai_*.mp3"))
    props = {"audio": f"jobs/{job}/voice.mp3", "musik": f"musik_el/{__import__('random').choice(musik).name}" if musik else None,
             "dauer": round(dauer, 2), "woerter": pw, "beats": out, "hook": [h.upper() for h in k["hook"]],
             "aufgabe": k.get("titel", ""), "promptSchlecht": _kurz(k["prompt_schlecht"], 110), "promptGut": _kurz(k["prompt_gut"], 190),
             "antwortSchlecht": _kurz(a, 130), "antwortGut": _kurz(b, 130), "trick": k["trick"], "cta": c, "sfx": sfx, "sprache": sprache, "serie": _serie(sprache), "stil": {x: y for x, y in (stil or {}).items() if x != "erzaehlung"},
             "shakes": sorted(set(round(t, 3) for t in shakes))}
    (ordner / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    p = subprocess.run([npx, "remotion", "render", "src/index.ts", "TryTricks", str((ordner / "video.mp4").resolve()),
                        f"--props={(ordner / 'props.json').resolve()}", "--log=error", "--concurrency=50%", "--crf=20"],
                       cwd=STUDIO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    shutil.rmtree(ziel, ignore_errors=True)
    if p.returncode:
        raise RuntimeError("Remotion: " + (p.stderr or p.stdout)[-800:])
    print(f"  Remotion TryTricks: {len(out)} Beats, {len(sfx)} Toene")


def video_kritik(ordner, thema, stil=None, nische="ai-tricks", autor_modell=None):
    raster = ordner / "raster.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ordner / "video.mp4"), "-vf", "fps=1,scale=216:384,tile=8x5",
                    "-frames:v", "1", str(raster)], check=True)
    import base64
    b64 = base64.b64encode(raster.read_bytes()).decode()
    stil = stil or "a bright, playful AI-tips channel"
    zahlen = gehirn.zahlen(nische)
    text = (f"You are a BRUTAL TikTok critic for {stil}. The grid shows one frame per second, left to right, row by row. "
            f"Topic: {thema}. Viewers decide in under ONE second whether to swipe. Judge like a bored viewer scrolling late at night.\n"
            "Scale: 10 = would go viral, 8 = clearly better than most creators in this niche, 7 = good, you would watch to the end, "
            "5 = generic template, 3 = broken. Most videos deserve 5-6; do not be polite.\n"
            "HARD CAPS: frame 1 has no big, instantly readable hook (bold text or a striking image) -> max 5; any text cut off, "
            "overlapping or too small for a phone -> max 5; the same layout or image for more than 4 seconds -> max 6; "
            "looks like a generic template -> max 6.\n"
            + (f"The channel's real numbers, use them to judge what matters most:\n{zahlen[:1200]}\n" if zahlen else "")
            + 'Return ONLY JSON: {"note": 1-10, "erster_frame": 1-10, "probleme": ["concrete, fixable"]}')
    import time
    for runde in range(4):      # Kritiker-Dienste fallen oft kurz aus (503/429/502) -> warten statt fertiges Video wegwerfen (08.12.)
        for name, frag in (("Gemini", kritiker_video._gemini), ("FreeLLM", kritiker_video._freellm)):
            try:
                txt = frag(text, b64)
                if txt:
                    u = gehirn._json(txt, key="note")
                    if u.get("note") is None:
                        continue
                    if autor_modell and name.lower() == autor_modell.lower():
                        print(f"  Kritiker ({name}) = Autor-Modell -> nicht verwenden")
                        continue
                    (ordner / "video_kritik.json").write_text(json.dumps(u, indent=1, ensure_ascii=False), encoding="utf-8")
                    print(f"  Video-Kritiker ({name}): Note {u.get('note')} {u.get('probleme', [])[:2]}")
                    return u
            except Exception as e:
                print(f"  Video-Kritiker {name} ausgefallen: {str(e)[:100]}")
        if runde < 3:
            print(f"  Video-Kritiker nicht erreichbar -> warte {60 * (runde + 1)} s")
            time.sleep(60 * (runde + 1))
    return None


IDEEN = ["ask the AI to ask you questions first", "give the AI a role and an audience", "ask for 3 options and a recommendation",
         "make the AI critique its own answer", "set a word limit and a format", "paste an example of the style you want",
         "ask it to explain like you are 12, then like an expert", "tell it what NOT to do", "ask for a step-by-step plan with times"]


FREMD = re.compile(r"\b(pdf|attach\w*|upload\w*|this (file|document|text|photo)|my (notes|document|file)|anhang|datei|hochgeladen\w*|"
                   r"lade\w* hoch|dieses? (dokument|foto|bild|text)|meine[nmr]? (notizen|datei|dokument))\b", re.I)


def richter(k, a, b, nische, cfg):
    """Gewinnt die Trick-Antwort wirklich? Nur dann lohnt sich das Video."""
    r = _ruf("Experiment-Richter",
             "Two answers to the same task. Answer B used a prompting trick. Judge strictly: did BOTH actually do the task "
             "(no refusal, no 'please upload', no request for missing info), and is B clearly and visibly better for a normal person?\n"
             f"TASK (normal prompt): {k['prompt_schlecht']}\nANSWER A: {_kurz(a, 1200)}\n\nTRICK PROMPT: {k['prompt_gut']}\nANSWER B: {_kurz(b, 1200)}\n"
             'Return ONLY JSON: {"beide_erledigt": true/false, "b_klar_besser": true/false, "grund": "..."}',
             nische, cfg, key="b_klar_besser", model="auto:smart")
    ok = bool(r.get("beide_erledigt")) and bool(r.get("b_klar_besser"))
    print(f"  Experiment-Richter: {'OK' if ok else 'verworfen'} - {str(r.get('grund', ''))[:120]}")
    return ok


def bauen(nische, cfg, thema):
    import random, team
    if not thema or len(str(thema)) < 8:
        thema = random.choice(IDEEN)
        print(f"  Kein Thema aus der Planung -> Ersatzidee: {thema}")
    for versuch in range(3):
        k = konzept(thema, nische, cfg)
        print(f"  Trick: {k['titel']} | {k['trick']}")
        if FREMD.search(k["prompt_schlecht"] + " " + k["prompt_gut"]):
            print("  Konzept braucht eine Datei/einen Anhang -> neues Konzept"); continue
        a, b = ausfuehren(k)
        if richter(k, a, b, nische, cfg):
            break
        thema = random.choice(IDEEN)
    else:
        raise RuntimeError("kein Trick-Experiment mit klarem Gewinner")
    stil = stil_waehlen()
    d = skript(k, a, b, nische, cfg, erz=stil["erzaehlung"])
    ht = [str(h).strip() for h in (d.get("hook_text") or []) if str(h).strip()]
    if 2 <= len(ht) <= 3 and all(len(h) <= 18 for h in ht):     # Bildschirm-Hook = gesprochene Zeile 1 (Kritik 08.12.: "LEVEL 1: LEVEL 100: SCHOCK")
        k["hook"] = ht
    c = d.get("cta") if isinstance(d.get("cta"), dict) else None
    if c and (len(str(c.get("frage", "")).split()) > 7 or len(str(c.get("a", ""))) > 22 or len(str(c.get("b", ""))) > 22):
        d["cta"] = ({"frage": "Welche Antwort ist besser?", "a": "Normal", "b": "Mit Trick"} if cfg.get("sprache") == "de"
                    else {"frage": "Which answer wins?", "a": "Normal", "b": "With the trick"})
    import tryai_studio
    fmt = tryai_studio.format_waehlen()
    print(f"  Format: {fmt}")
    if fmt != "neon_klassik":
        return _studio_bauen(fmt, k, a, b, d, nische, cfg, thema)
    beats = beats_pruefen(d, k)
    ordner = auto.OUT / nische / f"{datetime.date.today():%Y-%m-%d}_{auto.slug(k['titel'])}"
    if ordner.exists():
        ordner = ordner.with_name(ordner.name + datetime.datetime.now().strftime("-%H%M"))
    ordner.mkdir(parents=True)
    (ordner / "experiment.json").write_text(json.dumps({"konzept": k, "antwort_normal": a, "antwort_trick": b}, indent=1, ensure_ascii=False), encoding="utf-8")
    woerter, art, stimm_kritik = stimmen.stimme(d["zeilen"], cfg, ordner, thema, skript_note=d.get("_skript_note"))
    dauer = woerter[-1][1] + 1.2
    auto.ass(woerter, dauer, cfg["kanal"], cfg["akzent"], ordner / "sub.ass")
    starts, idx = [], 0
    for z in d["zeilen"]:
        starts.append(woerter[min(idx, len(woerter) - 1)][0]); idx += len(z.split())
    starts[0] = 0.0
    grenzen = starts + [dauer]
    render(ordner, k, a, b, d, beats, woerter, grenzen, dauer, stil, cfg.get("sprache", "en"))
    # Reparieren statt sperren (Nico 08.12.): bis zu 2 neue Schnitte mit anderem Look, der beste wird gepostet
    import shutil
    urteil = video_kritik(ordner, thema)
    note = urteil.get("note") if urteil else None
    beste = (float(note) if note is not None else 0.0, dict(stil))
    shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
    for runde in range(2):
        if note is not None and float(note) >= cfg.get("mindestnote", 6):
            break
        print(f"  Note {note} -> Reparatur {runde + 1}: neuer Schnitt mit anderem Look")
        stil = stil_waehlen(behalten={"erzaehlung": stil["erzaehlung"]})
        render(ordner, k, a, b, d, beats, woerter, grenzen, dauer, stil, cfg.get("sprache", "en"))
        u2 = video_kritik(ordner, thema)
        n2 = u2.get("note") if u2 else None
        if n2 is not None and float(n2) > beste[0]:
            beste = (float(n2), dict(stil)); shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
            urteil, note = u2, n2
    shutil.copy(ordner / "video_best.mp4", ordner / "video.mp4"); stil = beste[1]
    # SPERREN >= 8: Note < mindestnote (default 7) -> Video sperren
    mindestnote = cfg.get("mindestnote", 7)
    sperrt = False
    try:
        if note is not None and float(note) < mindestnote:
            print(f"  SPERREN: Note {note} < {mindestnote} -> Video wird nicht gepostet")
            (ordner / "SPERREN").write_text(f"Note {note} von {mindestnote} nicht erreicht\n", encoding="utf-8")
            sperrt = True
    except (TypeError, ValueError):
        pass
    cap = (d.get("caption") or k["titel"]).strip()
    hinweis = " | Antworten: echte Ausgaben eines kostenlosen KI-Modells" if cfg.get("sprache") == "de" else " | Answers: real outputs of a free AI model"
    (ordner / "caption.txt").write_text(cap + hinweis + "\n" + " ".join(cfg["hashtags"]) + " #fyp\n", encoding="utf-8")
    d.update(stil=stil, titel=k["titel"], thema=thema, stimme=art, stimm_kritik=stimm_kritik, video_note=note, beats=beats)
    (ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (ordner / "team.json").write_text(json.dumps(team.ROLLEN_LOG, indent=1, ensure_ascii=False), encoding="utf-8")
    q = auto.qc(ordner)
    (ordner / "REVIEW.md").write_text(
        f"# {k['titel']} ({nische})\n\nTrick: {k['trick']}\nNormal: {k['prompt_schlecht']}\nMit Trick: {k['prompt_gut']}\n"
        f"Stimme: {art} | Video-Note: {note}\nQC: {'OK' if q['ok'] else q['fehler']}\n\n" + "\n".join(f"- {z}" for z in d["zeilen"]) + "\n",
        encoding="utf-8")
    return k["titel"], q, sperrt


def _studio_bauen(fmt, k, a, b, d, nische, cfg, thema):
    """Kreativ-Motor: Direktor entwirft Szenen, Pruefer erzwingt Ehrlichkeit, Kritik wird repariert statt gesperrt."""
    import shutil, team, tryai_studio
    sprache = cfg.get("sprache", "en")
    ordner = auto.OUT / nische / f"{datetime.date.today():%Y-%m-%d}_{auto.slug(k['titel'])}"
    if ordner.exists():
        ordner = ordner.with_name(ordner.name + datetime.datetime.now().strftime("-%H%M"))
    ordner.mkdir(parents=True)
    (ordner / "experiment.json").write_text(json.dumps({"konzept": k, "antwort_normal": a, "antwort_trick": b}, indent=1, ensure_ascii=False), encoding="utf-8")
    woerter, art, stimm_kritik = stimmen.stimme(d["zeilen"], cfg, ordner, thema, skript_note=d.get("_skript_note"))
    dauer = woerter[-1][1] + 1.2
    auto.ass(woerter, dauer, cfg["kanal"], cfg["akzent"], ordner / "sub.ass")
    starts, idx = [], 0
    for z in d["zeilen"]:
        starts.append(woerter[min(idx, len(woerter) - 1)][0]); idx += len(z.split())
    starts[0] = 0.0
    if len(starts) > 1:
        starts[1] = min(starts[1], 2.2)          # Hook-Bild kurz halten
    grenzen = starts + [dauer]
    plan = tryai_studio.pruefen(tryai_studio.direktor(fmt, k, a, b, d, nische, cfg), fmt, k, a, b, d)
    tryai_studio.render(ordner, plan, d, woerter, grenzen, dauer, serie=_serie(sprache), sprache=sprache)
    urteil = video_kritik(ordner, thema, nische=nische)
    note = urteil.get("note") if urteil else None
    beste = (float(note) if note is not None else 0.0, plan)
    shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
    for runde in range(2):                       # Reparatur: Kritik geht an den Direktor zurueck
        if note is not None and float(note) >= cfg.get("mindestnote", 6):
            break
        probleme = "; ".join((urteil or {}).get("probleme", [])[:4]) or "make it more varied and readable"
        print(f"  Note {note} -> Reparatur {runde + 1}: {probleme[:120]}")
        try:
            plan2 = tryai_studio.pruefen(tryai_studio.direktor(fmt, k, a, b, d, nische, cfg, kritik=probleme), fmt, k, a, b, d)
            tryai_studio.render(ordner, plan2, d, woerter, grenzen, dauer, serie=_serie(sprache), sprache=sprache)
        except Exception as e:
            print(f"  Reparatur fehlgeschlagen: {str(e)[:150]}"); continue
        u2 = video_kritik(ordner, thema, nische=nische)
        n2 = u2.get("note") if u2 else None
        if n2 is not None and float(n2) > beste[0]:
            beste = (float(n2), plan2); shutil.copy(ordner / "video.mp4", ordner / "video_best.mp4")
            urteil, note = u2, n2
    shutil.copy(ordner / "video_best.mp4", ordner / "video.mp4"); plan = beste[1]
    # SPERREN >= 8: Note < mindestnote (default 7) -> Video sperren
    mindestnote = cfg.get("mindestnote", 7)
    sperrt = False
    try:
        if note is not None and float(note) < mindestnote:
            print(f"  SPERREN: Note {note} < {mindestnote} -> Video wird nicht gepostet")
            (ordner / "SPERREN").write_text(f"Note {note} von {mindestnote} nicht erreicht\n", encoding="utf-8")
            sperrt = True
    except (TypeError, ValueError):
        pass
    cap = (d.get("caption") or k["titel"]).strip()
    hinweis = " | Antworten: echte Ausgaben eines kostenlosen KI-Modells" if sprache == "de" else " | Answers: real outputs of a free AI model"
    (ordner / "caption.txt").write_text(cap + hinweis + "\n" + " ".join(cfg["hashtags"]) + " #fyp\n", encoding="utf-8")
    stil = {"format": fmt, "theme": plan["theme"], "tracker": plan["tracker"]["art"]}
    d.update(stil=stil, titel=k["titel"], thema=thema, stimme=art, stimm_kritik=stimm_kritik, video_note=note, szenen=plan["szenen"])
    (ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (ordner / "team.json").write_text(json.dumps(team.ROLLEN_LOG, indent=1, ensure_ascii=False), encoding="utf-8")
    q = auto.qc(ordner)
    (ordner / "REVIEW.md").write_text(f"# {k['titel']} ({nische}, Format {fmt})\n\nTrick: {k['trick']}\nVideo-Note: {note}\n\n"
                                      + "\n".join(f"- {z}" for z in d["zeilen"]) + "\n", encoding="utf-8")
    return k["titel"], q, sperrt

