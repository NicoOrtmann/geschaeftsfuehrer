"""Kreativ-Motor fuer Try AI (Nico 08.12.: 'nur Vorlagen bringt uns nichts').
Statt einer festen Vorlage: Format-Bibliothek (aus analysierten Erfolgs-Videos, gf/vorbilder/formate.json) ->
Kreativ-Direktor (FreeLLM) entwirft pro Video Theme, Tracker und fuer JEDEN Satz eine Szene aus dem TryStudio-Baukasten ->
Pruefer erzwingt Ehrlichkeit (Chat/Vorher-Nachher zeigen nur die echten Antworten, Zahlen nur echte Werte) ->
Renderer TryStudio. Kritik des Video-Kritikers geht als Reparatur-Auftrag zurueck an den Direktor (kein Sperren)."""
import json, pathlib, random, re, shutil, subprocess
import auto, gehirn

G = pathlib.Path(__file__).parent
STUDIO = G.parent / "studio"
FORMATE = json.loads((G / "vorbilder" / "formate.json").read_text(encoding="utf-8"))
VERLAUF = G / "tryai_formate.json"
ARTEN = ("titel", "chat", "vorher_nachher", "zahl", "balken", "liste", "slots", "klick", "terminal", "dialog", "wort")
THEMES = ("creme", "oled", "slate", "papier")


def format_waehlen():
    """Kein Format aus den letzten 2 Videos; bessere echte Zahlen (gewinner.json -> stil.format) werden oefter gezogen."""
    verlauf = json.loads(VERLAUF.read_text(encoding="utf-8")) if VERLAUF.exists() else []
    try:
        wertung = json.loads((G / "gewinner.json").read_text(encoding="utf-8"))["ai-tricks"]["stil"].get("format", {})
    except Exception:
        wertung = {}
    frei = [f for f in FORMATE if f not in verlauf[-2:]] or list(FORMATE)
    mittel = (sum(wertung.values()) / len(wertung)) if wertung else 1.0
    wahl = random.choices(frei, weights=[max(wertung.get(f, mittel), 0.05) ** 2 for f in frei])[0]
    VERLAUF.write_text(json.dumps((verlauf + [wahl])[-30:], ensure_ascii=False), encoding="utf-8")
    return wahl


def _ruf(rolle, prompt, nische, cfg):
    import team
    return team.ruf(rolle, prompt, nische, cfg, model="auto", key="szenen", mit_skills=True)


def direktor(fmt, k, a, b, d, nische, cfg, kritik=None):
    f = FORMATE[fmt]
    zeilen = "\n".join(f"{i}. {z}" for i, z in enumerate(d["zeilen"]))
    prompt = (
        "You are the creative director of the TikTok channel 'Try AI'. Design ONE video that looks like a premium, hand-made motion "
        "design piece, never like a template. Use this FORMAT as the backbone, but invent the details for THIS topic:\n"
        f"FORMAT '{fmt}': {f['beschreibung']}\nRULES: {' | '.join(f['regeln'])}\n\n"
        f"TOPIC/TRICK: {k['titel']} | trick: {k['trick']}\nNORMAL PROMPT: {k['prompt_schlecht']}\nTRICK PROMPT: {k['prompt_gut']}\n"
        f"REAL ANSWER (normal), {len(a)} characters: {a[:500]}\nREAL ANSWER (trick), {len(b)} characters: {b[:500]}\n\n"
        f"SPOKEN LINES (one scene per line, same order):\n{zeilen}\n\n"
        "Scene types you can use (choose per line what SHOWS that sentence best, vary them, never the same type 3x in a row):\n"
        "- titel: {zeile1: big headline max 28 chars, zeile2: highlighted line max 34 chars, icon: 1-3 chars or emoji-free symbol like 'KI' or '?'}\n"
        "- chat: {seite: 'vorher' (normal prompt + its real answer) or 'nachher' (trick prompt + its real answer), marke: badge max 14 chars like 'ZU LANG' / 'VIEL BESSER', durchstreichen: true/false}\n"
        "- vorher_nachher: {label_v, label_n} (shows both real answers stacked, bad one struck through)\n"
        "- zahl: {wert: a number that literally appears in that line OR one of the two real character counts, einheit: max 18 chars, unter: max 30 chars}\n"
        "- balken: {a_label, b_label} (compares the two real answer lengths as bars)\n"
        "- liste: {ueber: max 24 chars, punkte: 2-5 items max 26 chars each}\n"
        "- slots: {ueber, punkte} (empty dashed slots fill one after another - great for steps or a recipe)\n"
        "- klick: {frage: max 34 chars, knopf: max 16 chars, ergebnis: max 30 chars} (a cursor clicks a button in a clean UI card)\n"
        "- terminal: shows the REAL improved prompt being typed (filled in automatically, never invent commands)\n"
        "- dialog: {a: what the teacher robot says max 70 chars, b: what the confused learner robot answers max 70 chars}\n"
        "- wort: {worte: 2-3 words copied exactly from that line} (huge kinetic words, max once or twice)\n"
        "Every scene also gets 'tag' (breadcrumb, max 22 chars, uppercase topic of that moment) and 'schritt' (0 or the step number 1..5 for the progress tracker).\n"
        f"Pick theme from {list(THEMES)} (suggested for this format: {f['themes']}) and tracker art '{f['tracker']}' "
        "(zeitleiste needs 'labels': 3-5 very short labels like times or step names; ampeln/brotkrumen/keiner need none).\n"
        + (f"\nTHE LAST VERSION WAS CRITICISED FOR: {kritik}. Fix exactly these points with different scene choices.\n" if kritik else "")
        + '\nReturn ONLY JSON: {"theme": "", "tracker": {"art": "", "labels": []}, "szenen": [{"art": "", "tag": "", "schritt": 0, ...}]}')
    return _ruf("Kreativ-Direktor", prompt, nische, cfg)


def pruefen(r, fmt, k, a, b, d):
    """Ehrlichkeit + Lesbarkeit erzwingen; alles Unbrauchbare wird zu einer sicheren Szene repariert, nie verworfen."""
    f = FORMATE[fmt]
    zahlen_ok = {str(len(a)), str(len(b))}
    szenen, vorher = [], []
    roh = r.get("szenen") if isinstance(r.get("szenen"), list) else []
    for i, satz in enumerate(d["zeilen"]):
        z = dict(roh[i]) if i < len(roh) and isinstance(roh[i], dict) else {}
        art = str(z.get("art", "")).strip()
        if art not in ARTEN:
            art = "titel" if i == 0 else random.choice(["chat", "liste", "titel"])
        if art == "chat":
            gut = str(z.get("seite", "")).lower().startswith("n")
            z.update(seite="nachher" if gut else "vorher", prompt=k["prompt_gut"] if gut else k["prompt_schlecht"], antwort=b if gut else a)
        if art == "terminal":   # Lauf 08.12.: erfundene Befehle ("python exam_coach.py") -> nur der echte Prompt, in Zeilen umgebrochen
            import textwrap
            z["zeilen"] = textwrap.wrap(str(k.get("prompt_gut", "")), 34)[:5] or ["Prompt kopieren"]
        if art == "vorher_nachher":
            z.update(vorher=a, nachher=b)
        if art == "zahl":
            w = re.sub(r"[^\d]", "", str(z.get("wert", "")))
            if not w or (w not in re.sub(r"[.,]", "", satz) and w not in zahlen_ok):
                art = "balken"
        if art == "balken":
            z.update(a_wert=len(b), b_wert=len(a), einheit=" Z.", a_label="Mit Trick", b_label="Normal")   # feste Beschriftung = immer ehrlich
        if art in ("liste", "slots"):
            ps = [str(x)[:30] for x in (z.get("punkte") or []) if str(x).strip()][:5]
            if len(ps) < 2:
                ps = [str(x)[:30] for x in (k.get("schritte") or [])][:3] or ["Prompt kopieren", "Thema einsetzen", "Antwort prüfen"]
            z["punkte"] = ps
        if art == "wort":
            ws = [w for w in (z.get("worte") or []) if isinstance(w, str) and w.lower().strip(".,!?") in satz.lower()][:3]
            if len(ws) < 2 or vorher.count("wort") >= 2:
                art = "titel"; z.setdefault("zeile1", " ".join(satz.split()[:4]).upper())
            else:
                z["worte"] = [w.upper() for w in ws]
        if art == "titel":
            z["zeile1"] = str(z.get("zeile1") or " ".join(satz.split()[:4])).strip()[:32]
            z["zeile2"] = str(z.get("zeile2") or "")[:40]
        if art == "dialog" and not (z.get("a") and z.get("b")):
            art = "titel"; z.setdefault("zeile1", " ".join(satz.split()[:4]))
        if len(vorher) >= 2 and vorher[-1] == vorher[-2] == art:
            art = "wort" if art != "wort" else "titel"
            z.setdefault("worte", [w.upper() for w in satz.split()[:3]]); z.setdefault("zeile1", " ".join(satz.split()[:4]))
        z["art"] = art
        z["tag"] = str(z.get("tag") or "")[:24]
        try:
            z["schritt"] = max(0, min(5, int(z.get("schritt") or 0)))
        except (TypeError, ValueError):
            z["schritt"] = 0
        szenen.append(z); vorher.append(art)
    if szenen and szenen[0]["art"] != "titel":      # Lauf 08.12. 16:37: Frame 1 ohne fetten Hook -> Kritik 4/5. Szene 1 ist IMMER der Hook-Titel.
        hook = " ".join(str(h) for h in (k.get("hook") or []) if str(h).strip()) or " ".join(d["zeilen"][0].split()[:6])
        szenen[0] = {"art": "titel", "zeile1": hook[:32].rsplit(" ", 1)[0] if len(hook) > 32 else hook, "zeile2": "",
                     "tag": szenen[0].get("tag", ""), "schritt": 0}
        vorher[0] = "titel"
    theme = r.get("theme") if r.get("theme") in THEMES else random.choice(f["themes"])
    tr = r.get("tracker") if isinstance(r.get("tracker"), dict) else {}
    tracker = {"art": f["tracker"], "labels": [str(x)[:10] for x in (tr.get("labels") or [])][:5]}
    if tracker["art"] in ("zeitleiste", "ampeln") and not any(z["schritt"] for z in szenen):
        n = 0
        for z in szenen[1:-1]:                     # Fortschritt automatisch verteilen
            if z["art"] in ("chat", "liste", "slots", "klick", "vorher_nachher", "balken"):
                n = min(n + 1, 5); z["schritt"] = n
    return {"theme": theme, "tracker": tracker, "szenen": szenen}


# Nico 12.12.: harte Sperren "erster Bildwechsel <= 2,0 s" und "kein Bild > 4 s". Ursache Lauf 12.12. (erster Wechsel 25,8 s
# gemessen, Einstellungen 10-13 s): eine Szene pro SATZ. Die Vorlage teilt jetzt jede Einstellung > MAX_SZENE an Wortgrenzen.
HOOK_MAX = 1.8     # Puffer zu 2,0 s
MAX_SZENE = 3.5    # Puffer zu 4,0 s
_STOP = {"the", "and", "with", "that", "this", "your", "you", "for", "from", "just", "then", "what", "dann", "dass", "nicht",
         "eine", "einen", "einem", "einer", "und", "oder", "aber", "mit", "der", "die", "das", "den", "dem", "des", "ist", "sind",
         "wird", "auch", "noch", "nur", "wie", "was", "dir", "dich", "mir", "mich", "hier", "jetzt", "sofort", "ganz"}


def stichworte(worte, n=3):
    """Die laengsten Inhaltswoerter eines gesprochenen Stuecks, in Sprechreihenfolge, GROSS."""
    rein = [re.sub(r"[^\wÄÖÜäöüß-]", "", w) for w in worte]
    kand = [w for w in rein if len(w) >= 4 and w.lower() not in _STOP]
    top = set(sorted(kand, key=len, reverse=True)[:n])
    return [w.upper() for w in dict.fromkeys(w for w in kand if w in top)][:n]


def teilen(eintraege, woerter, weiter, max_s=MAX_SZENE, min_s=1.2):
    """Jede Einstellung laenger als max_s an Wortanfaengen in Stuecke <= max_s teilen. Stueck 1 behaelt die Szene (die Animation
    skaliert mit der Dauer), weitere Stuecke = weiter(original, worte_des_stuecks, nr) -> sichtbarer Bildwechsel."""
    out = []
    for x in eintraege:
        s, e, nr, cur = float(x["s"]), float(x["e"]), 0, float(x["s"])
        while e - cur > max_s:
            kand = [w[0] for w in woerter if cur + min_s < w[0] <= cur + max_s and e - w[0] >= 0.6]
            cut = max(kand) if kand else cur + max_s
            stueck = [w[2] for w in woerter if cur <= w[0] < cut]
            out.append({**(x if nr == 0 else weiter(x, stueck, nr)), "s": round(cur, 3), "e": round(cut, 3)})
            cur, nr = cut, nr + 1
        stueck = [w[2] for w in woerter if cur <= w[0] < e]
        out.append({**(x if nr == 0 else weiter(x, stueck, nr)), "s": round(cur, 3), "e": round(e, 3)})
    return out


def _weiter(x, stueck, nr):
    """TryStudio-Folgestueck: abwechselnd Wortwand (Stichworte) und Titel (erste Woerter) - beides grosser, neuer Bildinhalt."""
    sw = stichworte(stueck)
    basis = {"tag": x.get("tag", ""), "schritt": x.get("schritt", 0)}
    if nr % 2 == 1 and len(sw) >= 2:
        return {**basis, "art": "wort", "worte": sw}
    return {**basis, "art": "titel", "zeile1": " ".join(stueck[:4]).strip(".,!?")[:32] or " ".join(sw)[:32], "zeile2": ""}


def cta_szene(d, sprache):
    """Keyword-CTA (harte Sperre) als Schlussbild statt A/B-Karte; None, wenn die letzte Zeile keinen Keyword-CTA hat."""
    import kritiker_check
    w = kritiker_check.cta_wort((d.get("zeilen") or [""])[-1])
    return {"art": "wort", "worte": ["KOMMENTIERE" if sprache == "de" else "COMMENT", w]} if w else None


def render(ordner, plan, d, woerter, grenzen, dauer, musik=None, serie="", sprache="de"):
    job = re.sub(r"[^a-z0-9-]", "", ordner.name.lower())[:60]
    ziel = STUDIO / "public" / "jobs" / job
    ziel.mkdir(parents=True, exist_ok=True)
    shutil.copy(ordner / "voice.mp3", ziel / "voice.mp3")
    S = "sfx_el/tryai/"
    sfx = []
    def ton(t, n, v):
        if (STUDIO / "public" / S / f"{n}.mp3").exists():
            sfx.append({"t": round(max(0, t), 3), "f": S + n + ".mp3", "v": v})
    szenen, basis = [], []
    schluss = cta_szene(d, sprache)
    cta = None if schluss else (d.get("cta") if isinstance(d.get("cta"), dict) and all(d["cta"].get(x) for x in ("frage", "a", "b")) else None)
    for i, z in enumerate(plan["szenen"]):
        s, e = grenzen[i], grenzen[i + 1]
        if cta and i == len(plan["szenen"]) - 1:
            cta = {"s": round(s, 3), **{x: str(cta[x])[:40] for x in ("frage", "a", "b")}}
            ton(s, "boom", 0.45)
            break
        if schluss and i == len(plan["szenen"]) - 1:
            z = {**schluss, "tag": z.get("tag", ""), "schritt": z.get("schritt", 0)}
        basis.append({**z, "s": round(s, 3), "e": round(e, 3)})
    else:
        cta = None if not isinstance(cta, dict) or "s" not in cta else cta
    for z in teilen(basis, woerter, _weiter):
        s, e = z["s"], z["e"]
        szenen.append(z)
        ton(s, {"titel": "boom", "wort": "impact", "zahl": "whoosh", "chat": "swoosh", "klick": "pop"}.get(z["art"], "whoosh"), 0.35)
        if z["art"] == "chat":
            ton(s + 0.2, "typing", 0.25); ton(s + min(1.2, (e - s) * 0.4), "ding" if z["seite"] == "nachher" else "pop", 0.35)
        if z["art"] == "klick":
            ton(s + min(1.4, (e - s) * 0.5), "pop", 0.45); ton(s + min(1.6, (e - s) * 0.5 + 0.2), "success", 0.4)
        if z["art"] in ("liste", "slots"):
            for j in range(len(z.get("punkte", []))):
                ton(s + 0.15 + j * max(0.35, min(0.9, (e - s - 0.6) / max(1, len(z["punkte"])))), "pop", 0.3)
    musik_el = sorted((STUDIO / "public" / "musik_el").glob("tryai_*.mp3"))
    props = {"audio": f"jobs/{job}/voice.mp3", "musik": f"musik_el/{random.choice(musik_el).name}" if musik_el else None,
             "dauer": round(dauer, 2), "woerter": [{"s": s, "e": e, "t": w} for s, e, w in woerter], "szenen": szenen, "sfx": sfx,
             "cta": cta if isinstance(cta, dict) and "s" in cta else None, "theme": plan["theme"], "tracker": plan["tracker"],
             "serie": serie, "sprache": sprache}
    (ordner / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    p = subprocess.run([npx, "remotion", "render", "src/index.ts", "TryStudio", str((ordner / "video.mp4").resolve()),
                        f"--props={(ordner / 'props.json').resolve()}", "--log=error", "--concurrency=50%", "--crf=20"],
                       cwd=STUDIO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError("Remotion TryStudio: " + (p.stderr or p.stdout)[-800:])
    print(f"  TryStudio: {len(szenen)} Szenen, Theme {plan['theme']}, Tracker {plan['tracker']['art']}, {len(sfx)} Toene")
