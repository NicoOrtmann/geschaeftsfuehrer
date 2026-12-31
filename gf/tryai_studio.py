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


def _titel(satz):
    text = " ".join(satz.split())
    stelle = text.rfind(" ", 0, 33) if len(text) > 32 else -1
    return {"zeile1": text[:stelle] if stelle > 0 else text, "zeile2": text[stelle + 1:] if stelle > 0 else ""}


def _zahl_passt(z, satz, zahlen_ok):
    # TryStudio rendert nur positive ganze Ziffernfolgen. 1,5 würde zu 15, -12 zu 12.
    wert = str(z.get("wert", "")).strip()
    einheit = str(z.get("einheit") or "").strip()
    if not re.fullmatch(r"[0-9]{1,15}", wert):
        return False
    if wert in zahlen_ok and einheit.casefold() in {"zeichen", "characters"}:
        return True
    return bool(re.search(rf"(?<![\w+−-])(?<!\d[.,]){wert}(?!\d|[.,]\d)\s*{re.escape(einheit)}(?!\w)", satz, re.I))


def pruefen(r, fmt, k, a, b, d):
    """Ehrlichkeit + Lesbarkeit erzwingen; alles Unbrauchbare wird zu einer sicheren Szene repariert, nie verworfen."""
    f = FORMATE[fmt]
    zahlen_ok = {str(len(a)), str(len(b))}
    # Ganze Zeilen statt Worttreffer. Aus „nicht 100% kostenlos“ darf
    # kein Versprechen werden, auch wenn es wörtlich in der Antwort steht.
    material = {zeile.strip().casefold() for text in (*d["zeilen"], a, b, k["prompt_gut"])
                for zeile in text.splitlines() if zeile.strip()}

    def enthalten(text):
        return isinstance(text, str) and text.strip().casefold() in material

    szenen, vorher = [], []
    roh = r.get("szenen") if isinstance(r.get("szenen"), list) else []
    for i, satz in enumerate(d["zeilen"]):
        z = dict(roh[i]) if i < len(roh) and isinstance(roh[i], dict) else {}
        art = str(z.get("art", "")).strip()
        if i == 0 or art not in ARTEN:
            # Cover, sichtbarer Titel und Hook-Prüfung beziehen sich auf dieselbe Endfassung.
            art, z = "titel", _titel(satz)
        verneint = re.search(r"\b(?:nicht|nie|niemals|kein(?:e|en|em|er|es)?|ohne|weder|no|not|never|without|cannot)\b|n['’]t\b", satz, re.I)
        if verneint and art in ("zahl", "wort"):
            art, z = "titel", _titel(satz)
        if art == "terminal":
            import textwrap
            zeilen = textwrap.wrap(k["prompt_gut"], 38, break_long_words=False, break_on_hyphens=False)
            if len(zeilen) <= 6 and all(len(zeile) <= 38 for zeile in zeilen):
                z["zeilen"] = zeilen
            else:   # Das Terminal zeigt nur sechs Zeilen. Der Chat übernimmt den vollständigen Prompt.
                art, z = "chat", {"seite": "nachher"}
        if art == "chat":
            gut = str(z.get("seite", "")).strip().lower() == "nachher"
            z.pop("marke", None)
            z.pop("fenster", None)
            z["durchstreichen"] = not gut and z.get("durchstreichen") is True
            z.update(seite="nachher" if gut else "vorher", prompt=k["prompt_gut"] if gut else k["prompt_schlecht"], antwort=b if gut else a)
        if art == "vorher_nachher":
            z.pop("label_v", None)
            z.pop("label_n", None)
            z.update(vorher=a, nachher=b)
        if art == "zahl":
            if not _zahl_passt(z, satz, zahlen_ok):
                art = "balken"
            elif not enthalten(z.get("unter")):
                z.pop("unter", None)
        if art == "balken":
            z.pop("max", None)
            z.update(a_wert=len(b), b_wert=len(a), einheit=" Z.", a_label="Mit Trick", b_label="Normal")   # feste Beschriftung = immer ehrlich
        if art in ("liste", "slots"):
            for punkte in (z.get("punkte"), k.get("schritte")):
                if (isinstance(punkte, list) and 2 <= len(punkte) <= 5
                        and all(enthalten(p) and len(p.strip()) <= 30 for p in punkte)):
                    if not enthalten(z.get("ueber")):
                        z.pop("ueber", None)
                    z["punkte"] = [p.strip() for p in punkte]
                    break
            else:
                art, z = "titel", _titel(satz)
        if art == "wort":
            gesprochen = set(re.findall(r"\w+(?:-\w+)*", satz.casefold()))
            worte = z["worte"] if isinstance(z.get("worte"), list) else []
            ws = [w for w in worte if isinstance(w, str) and w.casefold().strip(".,!?") in gesprochen][:3]
            if len(ws) < 2 or vorher.count("wort") >= 2:
                art, z = "titel", _titel(satz)
            else:
                z["worte"] = [w.upper() for w in ws]
        felder = {"dialog": ("a", "b"), "klick": ("frage", "knopf", "ergebnis")}
        if art in felder and not all(enthalten(z.get(feld)) for feld in felder[art]):
            art, z = "titel", _titel(satz)
        if len(vorher) >= 2 and vorher[-1] == vorher[-2] == art and not verneint:
            art = "wort" if art != "wort" else "titel"
            z = {"worte": [w.upper() for w in satz.split()[:3]]} if art == "wort" else _titel(satz)
        if art == "titel":
            z = {**_titel(satz), "schritt": z.get("schritt")}
        z["art"] = art
        tag = z.get("tag")
        z["tag"] = tag if enthalten(tag) and len(tag) <= 24 else ""
        try:
            z["schritt"] = max(0, min(5, int(z.get("schritt") or 0)))
        except (TypeError, ValueError, OverflowError):
            z["schritt"] = 0
        szenen.append(z); vorher.append(art)
    # Der Schluss wird vom CTA ersetzt. Eine Demo dort wäre unsichtbar.
    mittelteil = szenen[1:-1]
    seiten = {z["seite"] for z in mittelteil if z["art"] == "chat"}
    if mittelteil and len(seiten) < 2 and not any(z["art"] == "vorher_nachher" for z in mittelteil):
        platz = next((i for i in range(len(szenen) - 2, 0, -1) if szenen[i]["art"] not in ("terminal", "chat")), -2)
        szenen[platz] = dict(art="vorher_nachher", vorher=a, nachher=b, tag="", schritt=szenen[platz]["schritt"])
    theme = r.get("theme") if r.get("theme") in THEMES else random.choice(f["themes"])
    tr = r.get("tracker") if isinstance(r.get("tracker"), dict) else {}
    labels = tr.get("labels")
    if not (isinstance(labels, list) and 3 <= len(labels) <= 5
            and all(isinstance(x, str) and 0 < len(x.strip()) <= 10
                    and (enthalten(x) or re.fullmatch(r"[A-E1-5]", x)) for x in labels)):
        labels = []  # TryStudio zeigt dann die tatsächlichen Schrittnummern.
    tracker = {"art": f["tracker"], "labels": labels}
    if tracker["art"] in ("zeitleiste", "ampeln") and not any(z["schritt"] for z in szenen):
        n = 0
        for z in szenen[1:-1]:                     # Fortschritt automatisch verteilen
            if z["art"] in ("chat", "liste", "slots", "klick", "vorher_nachher", "balken"):
                n = min(n + 1, 5); z["schritt"] = n
    return {"theme": theme, "tracker": tracker, "szenen": szenen}


# Nico 12.12.: harte Sperren "erster Bildwechsel <= 2,0 s" und "kein Bild > 4 s". Ursache Lauf 12.12. (erster Wechsel 25,8 s
# gemessen, Einstellungen 10-13 s): eine Szene pro SATZ. Die Vorlage teilt jetzt jede Einstellung > MAX_SZENE an Wortgrenzen.
HOOK_MAX = 1.6     # Puffer zu 2,0 s (12.12.: bei 1,8 mass die 5-fps-Messung den Wechsel bei genau 2,0 s)
MAX_SZENE = 3.5    # Puffer zu 4,0 s
_STOP = {"the", "and", "with", "that", "this", "your", "you", "for", "from", "just", "then", "what", "dann", "dass", "nicht",
         "eine", "einen", "einem", "einer", "und", "oder", "aber", "mit", "der", "die", "das", "den", "dem", "des", "ist", "sind",
         "wird", "auch", "noch", "nur", "wie", "was", "dir", "dich", "mir", "mich", "hier", "jetzt", "sofort", "ganz", "sich",
         "mehr", "alle", "alles", "kann", "kannst", "wenn", "weil", "diese", "dieser", "dieses", "dein", "deine", "deinen", "mein",
         "meine", "haben", "hast", "werden", "über", "unter", "immer", "schon", "einfach", "wirklich", "statt", "eben", "selbst",
         "will", "have", "more", "about", "because", "every", "really", "into", "them", "they", "their", "there", "here", "when"}


def stichworte(worte, n=3):
    """Die laengsten Inhaltswoerter eines gesprochenen Stuecks, in Sprechreihenfolge, GROSS."""
    rein = [re.sub(r"[^\wÄÖÜäöüß-]", "", w) for w in worte]
    kand = [w for w in rein if len(w) >= 4 and w.lower() not in _STOP]
    top = set(sorted(kand, key=len, reverse=True)[:n])
    return [w.upper() for w in dict.fromkeys(w for w in kand if w in top)][:n]


# Nico 12.12.: Folgestuecke wechseln zwischen mind. 3 Arten, nie zwei Stichwort-Karten hintereinander:
# (a) zoom = Punch-in in die laufende Szene (Animation laeuft ueber die Originaldauer weiter), (b) wort = Stichwort-Karte im
# Kanal-Look, (c) symbol = Icon zum gesprochenen Wort (feste Wortliste, keine KI).
SYMBOLE = {"prompt": "⌨️", "chatgpt": "🤖", "gpt": "🤖", "ki": "🤖", "ai": "🤖", "antwort": "💬", "answer": "💬", "liste": "📋",
           "list": "📋", "lernplan": "🗓️", "plan": "🗓️", "zeit": "⏱️", "time": "⏱️", "sekund": "⏱️", "second": "⏱️", "minut": "⏱️",
           "geld": "💰", "money": "💰", "euro": "💶", "lern": "📚", "learn": "📚", "schul": "🎒", "school": "🎒", "prüfung": "📝",
           "exam": "📝", "fehler": "❌", "falsch": "❌", "wrong": "❌", "mistake": "❌", "richtig": "✅", "besser": "✅", "better": "✅",
           "idee": "💡", "idea": "💡", "trick": "🪄", "geheim": "🤫", "secret": "🤫", "niemals": "⚠️", "never": "⚠️", "warn": "⚠️",
           "schnell": "⚡", "fast": "⚡", "sofort": "⚡", "foto": "📸", "photo": "📸", "bild": "🖼️", "image": "🖼️", "video": "🎬",
           "musik": "🎵", "music": "🎵", "mail": "📧", "schreib": "✍️", "write": "✍️", "text": "📝", "sprach": "🗣️", "spanisch": "🗣️",
           "englisch": "🗣️", "english": "🗣️", "language": "🗣️", "reise": "✈️", "travel": "✈️", "rezept": "🍝", "recipe": "🍝",
           "essen": "🍽️", "food": "🍽️", "sport": "🏋️", "fitness": "🏋️", "training": "🏋️", "code": "💻", "program": "💻",
           "bewerb": "💼", "job": "💼", "arbeit": "💼", "work": "💼", "ziel": "🎯", "goal": "🎯", "frage": "❓", "question": "❓",
           "schritt": "👣", "step": "👣", "kopier": "📋", "copy": "📋", "vorlage": "📄", "template": "📄", "buch": "📖", "book": "📖",
           "handy": "📱", "phone": "📱", "gehirn": "🧠", "brain": "🧠", "denk": "🧠", "wachs": "📈", "grow": "📈", "verwirr": "🌀",
           "chaos": "🌀", "textwüst": "🏜️", "wüste": "🏜️", "klar": "🔍", "clear": "🔍", "struktur": "🧱", "zusammenfass": "🧾",
           "summar": "🧾", "kommentar": "💬", "comment": "💬", "freund": "🤝", "friend": "🤝", "zuhause": "🏠", "home": "🏠"}
ZOOM_ZIEL = {"chat": (50, 44), "terminal": (45, 28), "vorher_nachher": (50, 48), "liste": (42, 45), "slots": (42, 45),
             "vergleich": (50, 50), "prompt": (45, 45), "schritte": (40, 48), "balken": (50, 40), "zahl": (50, 42), "klick": (50, 45)}
ROTATION = ("zoom", "symbol", "wort")
KEIN_ZOOM = ("wort", "hook", "titel", "symbol")   # Zoom in eine Textkarte waere wieder eine Textkarte


def symbol_fuer(worte):
    """(Icon, Wort) zum ersten gesprochenen Wort mit Eintrag in SYMBOLE, sonst None."""
    for w in worte:
        wl = re.sub(r"[^\wäöüß]", "", w.lower()).replace("ae", "ä").replace("oe", "ö").replace("ue", "ü")
        for key, icon in SYMBOLE.items():
            if wl == key or (len(key) >= 4 and wl.startswith(key)):
                return icon, re.sub(r"[^\wÄÖÜäöüß-]", "", w).upper()
    return None


def _folge(x, stueck, art_davor, zaehler, art_danach=None, ohne_symbol=False):
    art_davor = "zoom" if art_davor == "__zoom__" else art_davor
    """Art des Folgestuecks: Rotation zoom -> symbol -> wort ueber das ganze Video, mit Regeln (kein Wort nach Wort, kein Zoom
    in eine Textkarte, Symbol nur mit passendem Icon); bleibt nichts: Symbol ✨ + Stichwort."""
    sw = stichworte(stueck)
    sym = symbol_fuer(stueck)
    basis = {k: x[k] for k in ("tag", "schritt") if k in x}
    if ohne_symbol:   # Themenkarten: das Motiv bleibt, nur die Einstellung wechselt (nah / ganz) - keine Zierszenen
        z = {k: v for k, v in x.items() if k != "folge"}
        if art_davor == "zoom":
            return {**z, "folge": "ganz"}
        return {**z, "zoom": {"k": 1.15, "x": 50, "y": ZOOM_ZIEL.get(x.get("art"), (50, 44))[1]}, "folge": "zoom"}
    if x.get("cta"):   # Schluss-CTA: Folgestuecke halten das Keyword im Bild, abwechselnd Sprechblase + WORT und CTA-Karte
        if art_davor == "symbol":
            return {**x, "folge": "wort"}
        return {**basis, "art": "symbol", "icon": "💬", "wort": (x.get("worte") or [""])[-1], "folge": "symbol"}
    for i in range(3):
        art = ROTATION[(zaehler + i) % 3]
        if art == "zoom" and x.get("art") not in KEIN_ZOOM and art_davor != "zoom":   # zwei Punch-ins am Stueck = kein Wechsel
            zx, zy = ZOOM_ZIEL.get(x.get("art"), (50, 44))
            z = {k: v for k, v in x.items() if k not in ("stempel", "sticker", "robo", "folge")}
            return {**z, "zoom": {"k": 1.15, "x": 50, "y": zy}, "folge": "zoom"}   # 12.12.: 1,45 schnitt Karten am Rand ab
        if art == "symbol" and art_davor != "symbol":   # passendes Icon, sonst ✨ + Stichwort (sonst fiele die dritte Art weg)
            icon, wort = sym or ("✨", (sw or [w.upper() for w in stueck[:1]] or [""])[0])
            return {**basis, "art": "symbol", "icon": icon, "wort": wort, "folge": "symbol"}
        if art == "wort" and "wort" not in (art_davor, art_danach) and sw:
            return {**basis, "art": "wort", "worte": sw, "folge": "wort"}
    return {**basis, "art": "symbol", "icon": "✨", "wort": (sw or [w.upper() for w in stueck[:1]] or [""])[0], "folge": "symbol"}


def teilen(eintraege, woerter, max_s=MAX_SZENE, min_s=1.2, ohne_symbol=False):
    """Jede Einstellung laenger als max_s an Wortanfaengen in Stuecke <= max_s teilen. Stueck 1 behaelt die Szene; geteilte Szenen
    tragen basis_s/basis_e, damit ihre Animation ueber die Originaldauer laeuft (kein Neustart beim Punch-in).
    Folgestuecke: siehe _folge. Danach: nie zwei Wort-Karten hintereinander (auch nicht vor der CTA-Karte)."""
    out, zaehler = [], 0
    for idx, x in enumerate(eintraege):
        s, e, nr, cur = float(x["s"]), float(x["e"]), 0, float(x["s"])
        geteilt = e - s > max_s
        while True:
            if e - cur > max_s:
                kand = [w[0] for w in woerter if cur + min_s < w[0] <= cur + max_s and e - w[0] >= 0.6]
                cut = max(kand) if kand else cur + max_s
            else:
                cut = e
            stueck = [w[2] for w in woerter if cur <= w[0] < cut]
            if nr == 0:
                teil = {**x, **({"basis_s": round(s, 3), "basis_e": round(e, 3)} if geteilt else {})}
            else:
                davor = ("__zoom__" if out[-1].get("zoom") else out[-1]["art"]) if out else None
                danach = eintraege[idx + 1]["art"] if cut >= e and idx + 1 < len(eintraege) else None   # Vorausschau (z. B. CTA-Karte)
                teil = _folge(x, stueck, davor, zaehler, danach, ohne_symbol)
                zaehler += 1
                if teil.get("zoom"):
                    teil.update(basis_s=round(s, 3), basis_e=round(e, 3))
            out.append({**teil, "s": round(cur, 3), "e": round(cut, 3)})
            if cut >= e:
                break
            cur, nr = cut, nr + 1
    for i in range(1, 0 if ohne_symbol else len(out)):   # Wort-Karte direkt neben Wort-Karte (z. B. vor dem CTA) -> das Folgestueck wird Symbol
        if out[i]["art"] == "wort" and out[i - 1]["art"] == "wort":
            j = i - 1 if out[i - 1].get("folge") else i if out[i].get("folge") else None
            if j is not None:
                sym = symbol_fuer(out[j].get("worte") or []) or ("✨", (out[j].get("worte") or [""])[0])
                out[j] = {**{k: v for k, v in out[j].items() if k != "worte"}, "art": "symbol", "icon": sym[0], "wort": sym[1], "folge": "symbol"}
    return out


def arten_zaehlen(szenen):
    """Fuer den Trockenlauf-Bericht: Folgestuecke je Art + Szenen-Arten insgesamt."""
    from collections import Counter
    return {"folge": dict(Counter(z.get("folge") for z in szenen if z.get("folge"))), "alle": dict(Counter(z["art"] for z in szenen))}


def cta_szene(d, sprache):
    """Keyword-CTA (harte Sperre) als Schlussbild statt A/B-Karte; None, wenn die letzte Zeile keinen Keyword-CTA hat."""
    import kritiker_check
    w = kritiker_check.cta_wort((d.get("zeilen") or [""])[-1])
    return {"art": "wort", "worte": ["KOMMENTIERE" if sprache == "de" else "COMMENT", w], "cta": True} if w else None


def render(ordner, plan, d, woerter, grenzen, dauer, musik=None, serie="", sprache="de", wahl=None):
    import looks
    job = re.sub(r"[^a-z0-9-]", "", ordner.name.lower())[:60]
    ziel = STUDIO / "public" / "jobs" / job
    ziel.mkdir(parents=True, exist_ok=True)
    shutil.copy(ordner / "voice.mp3", ziel / "voice.mp3")
    S = "sfx_el/tryai/"
    sfx = []
    def ton(t, n, v):
        if wahl:   # S3: Klang-Signatur je Look
            f = looks.ton_pfad(n, S, wahl["look"], "ai-tricks")
            if f:
                sfx.append({"t": round(max(0, t), 3), "f": f, "v": v})
        elif (STUDIO / "public" / S / f"{n}.mp3").exists():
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
    for z in teilen(basis, woerter):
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
    komp = "TryStudio"
    if wahl:   # S3: Look-Komposition (60 fps), Cover = Frame 0 mit gesprochenem Hook, Keyword-CTA als Schlussbild
        import kritiker_check
        komp = wahl["komposition"]
        props["look"] = wahl["look"]
        if wahl.get("musik"):
            props["musik"] = wahl["musik"]
        else:   # Review: Pool leer -> tatsaechlich genutzte Datei ins Gedaechtnis
            wahl["musik"] = props["musik"]
        props["cover"] = {"layout": wahl["cover"], "e": round(grenzen[1] if len(grenzen) > 2 else 1.6, 3), "hook": str(d["zeilen"][0])}
        wort = kritiker_check.cta_wort(d["zeilen"][-1])
        if wort:
            props["kw"] = {"s": round(grenzen[-2], 3), "wort": wort, "label": looks.texte(sprache)["kommentiere"]}
    labels = looks.texte(sprache)
    for z in props["szenen"]:
        if z["art"] == "vorher_nachher":
            z.update(label_v=labels["vorher"], label_n=labels["nachher"])
        if z["art"] == "balken":
            z.update(a_label=labels["mit"], b_label=labels["ohne"])
    (ordner / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False), encoding="utf-8")
    npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
    p = subprocess.run([npx, "remotion", "render", "src/index.ts", komp, str((ordner / "video.mp4").resolve()),
                        f"--props={(ordner / 'props.json').resolve()}", "--log=error", "--concurrency=50%", "--crf=20"],
                       cwd=STUDIO, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode:
        raise RuntimeError(f"Remotion {komp}: " + (p.stderr or p.stdout)[-800:])
    if wahl:
        vor, nach, tp = looks.lautheit_normalisieren(ordner / "video.mp4")
        if vor is not None:
            print(f"  Lautheit: {vor:.1f} -> {nach:.1f} LUFS, True Peak {tp:.1f} dBTP")
    print(f"  {komp}: {len(szenen)} Szenen, Theme {plan['theme']}, Tracker {plan['tracker']['art']}, {len(sfx)} Toene")
