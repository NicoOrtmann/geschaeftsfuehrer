"""S2 Serien-Gedaechtnis (PROMPT.md S2.1-S2.2, 13.12.): letzte 15 Posts je Konto mit Hook, Hook-Mechanismus, Thema,
Themenfamilie, Quelle (+ Lizenzen), Aufgaben-Domaene (Try AI), Format/Look, Musik, Stimme.
Quelle der Wahrheit ist posted.json (im Repo, ueberlebt Neustarts und Cloud-Laeufe). Alte Eintraege ohne die neuen Felder
werden beim Lesen per Code nachklassifiziert. Bei Entwuerfen (GF_POSTEN=0) zaehlen zusaetzlich die lokalen Entwuerfe
(entwuerfe.json), damit vier Trockenlaeufe hintereinander sich gegenseitig sehen - in der Produktion nie.

Harte Sperren als Code (Nico 11.12.): Hook/Thema Jaccard >= 0,5 (letzte 8, kritiker_check.aehnlich), gleiche Quelle,
gleiche Aufgaben-Domaene wie einer der letzten 5, gleicher Hook-Mechanismus wie einer der letzten 3.
Hook-Bibliothek: 8 Typen (SYNTHESE 11.12. Abschnitt 3), Rotation = am laengsten nicht benutzter erlaubter Typ;
Echoes 'zahl' (Zahl + Grauen) hoechstens 25 % der letzten 8."""
import datetime, json, os, pathlib, re

ROOT = pathlib.Path(__file__).parent
ENTWUERFE = ROOT / "out" / "_entwuerfe.json"   # Review 13.12.: nicht unter gf/*.json (Workflow-git-add-Schleife)
N_GEDAECHTNIS = 15
SPERRE_MECHANISMUS = 3
SPERRE_DOMAENE = 5
SPERRE_FAMILIE = 2
FRIST_H = 72   # 31.12.: ohne Zeitgrenze sperrten dieselben letzten Posts nach einer Pause für immer
ZAHL_QUOTE_ECHOES = 0.25

# Hook-Bibliothek: Typ -> (Beschreibung fuers Modell, Muster fuer beide Sprachen). Reihenfolge = Prioritaet der Erkennung.
HOOKS = {
    "pov": ("POV / scene: drop the viewer into the moment ('POV: ...', 'Imagine ...', 'Stell dir vor ...').",
            r"^\s*(pov\b|imagine\b|picture this|stell dir vor|du bist\b|you are\b|you're\b)"),
    "liste": ("List promise: a small number of items, the last one is the strongest ('3 ...', 'Drei ...').",
              r"^\s*(\d+|two|three|four|five|seven|ten|zwei|drei|vier|fuenf|fünf|sieben|zehn)\s+(\w+\s+){0,2}"
              r"(things|ways|tricks|signs|reasons|mistakes|prompts|cases|clues|dinge|wege|tricks|zeichen|gruende|gründe|fehler|prompts|faelle|fälle|hinweise)\b"),
    "warnung": ("Warning / stop: tell the viewer to stop doing something or what never to do ('Never ...', 'Hoer auf ...').",
                r"^\s*(never|stop|don'?t|do not|warning|careful|niemals|nie wieder|hoer auf|hör auf|schluss mit|lass das|vorsicht|achtung|warnung)\b"
                r"|\b(never|niemals|nie)\s+(do|say|ask|type|use|trust|eat|touch|sag\w*|frag\w*|tipp\w*|nutz\w*|mach\w*)\b"),
    "frage": ("Direct question to the viewer that they cannot answer yet ('Why would ...?', 'Wusstest du ...?').",
              r"\?\s*$"),
    "geheimnis": ("Curiosity gap: withhold the key name or answer ('Nobody knows who ...', 'Diesen Trick kennt kaum wer').",
                  r"\b(nobody|no one|unsolved|never (been )?(found|solved|explained|identified)|secret|kaum wer|keiner weiss|keiner weiß|niemand|geheim\w*|ungeklaert|ungeklärt|bis heute)\b"
                  r"|^\s*(this|these|dieser|diese|dieses|diesen)\s+(one\s+|eine\w*\s+)?(trick|prompt|line|word|sentence|detail|zeile|satz|wort|zusatz|befehl)\b"),
    "beleg": ("Document / witness first: start from a real record, report, letter or quote ('The police report says ...').",
              r"\b(report|record|letter|diary|witness\w*|police|logbook|telegram|newspaper|document\w*|archive\w*|bericht|protokoll|brief|zeug\w*|tagebuch|akte|zeitung|logbuch)\b"),
    "zahl": ("Number + shock: one concrete number with a disturbing consequence ('113 throats ...', 'In 1923 ...').",
                    r"\d|\b(hundred|thousand|million|dozens?|hundert|tausend|millionen?|dutzend)\b"),
    "ergebnis": ("Result first / bold claim: state the surprising result or outcome right away.", r""),
}
TYP_KANAL = {
    "geschichte": ["pov", "liste", "warnung", "frage", "beleg", "geheimnis", "zahl", "ergebnis"],
    "ai-tricks": ["pov", "liste", "warnung", "frage", "beleg", "geheimnis", "zahl", "ergebnis"],
}
BEISPIEL = {   # Struktur-Vorlagen statt fester Beispiel-Hooks (feste Beispiele wurden woertlich kopiert, 10.-13.12.)
    "de": {"pov": "POV: <Situation, in der der Zuschauer steckt>", "liste": "<Zahl> <Dinge>, die <Ergebnis> - <Nr. 3> ist <Wertung>",
           "warnung": "<Verbot/Stopp> + <konkreter Fehler>", "frage": "<Warum/Wie/Wusstest du> ... ?",
           "beleg": "<Quelle/Zeuge> + <ueberraschende Aussage>", "zahl": "<konkrete Zahl> + <Folge>",
           "geheimnis": "<Ergebnis>, aber <Name/Loesung zurueckgehalten>", "ergebnis": "<ueberraschendes Ergebnis zuerst>"},
    "en": {"pov": "POV: <the situation the viewer is in>", "liste": "<number> <things> that <result> - #<n> is <verdict>",
           "warnung": "<stop/never> + <concrete mistake>", "frage": "<Why/How> ... ?",
           "beleg": "<record/witness> + <surprising statement>", "zahl": "<concrete number> + <consequence>",
           "geheimnis": "<result>, but <name/answer withheld>", "ergebnis": "<surprising result first>"},
}

# Try AI: Aufgaben-Domaenen (konzept() erlaubt nur Textaufgaben)
DOMAENEN = {
    "lernen": r"lernplan|lernwoche|lern|study|lernplan|pruefung|prüfung|vokabel|klausur|exam|mathe|üben|ueben|practice|schule|school|lesson",
    "schreiben": r"schreib|text|mail|e-mail|brief|bewerbung|anschreiben|aufsatz|essay|caption|post|write|letter|nachricht|textwüste|textwueste",
    "planen": r"(?<!lern)plan|routine|reise|trip|urlaub|termin|schedule|organis|einkauf|budget|meal|essen",
    "erklaeren": r"erklär|erklaer|explain|versteh|einfach|kompliziert|eli5|konzept|zusammenhang",
    "entscheiden": r"entscheid|decide|vergleich|compare|pro und contra|pros|option|wahl|kaufen|choose",
    "zusammenfassen": r"zusammenfass|summar|kurzfassung|tl;dr|kernpunkte|stichpunkt|key points|kürz|kuerz|füllw|fuellw|knapp|shorten|concise",
    "ehrlichkeit": r"lüg|lueg|ehrlich|fakt|quelle|halluzin|honest|wahr|fehlerhaft|check|prüf|pruef",
    "kreativ": r"idee|ideen|kreativ|geschichte|story|witz|name|brainstorm|gedicht|creative",
}
# Echoes: Themenfamilien (rotieren: nicht dieselbe wie einer der letzten 2)
FAMILIEN = {   # Review 13.12.: nur ganze Woerter/Wortanfaenge (vorher 'ship' in 'relationship', 'eel' in 'steel')
    "verschwinden": r"\b(vanish\w*|disappear\w*|missing|lost at sea|verschw\w*|never found|without a trace)\b",
    "verbrechen": r"\b(murder\w*|kill(ed|er|ing|s)?|robber\w*|heist|crimes?|victims?|poison\w*|mord\w*|verbrechen|throats?|corpses?)\b",
    "see": r"\b(ships?|sea|oceans?|vessels?|sailors?|crew|boats?|lifeboats?|harbou?r|wrecks?|shipwreck\w*|schiff\w*)\b",
    "katastrophe": r"\b(explosions?|disasters?|floods?|fires?|eruptions?|blasts?|collapse\w*|earthquakes?|avalanche\w*|crash\w*|gas cloud)\b",
    "kreatur": r"\b(beasts?|creatures?|monsters?|wol(f|ves)|dogs?|eels?|animals?|bigfoot|cryptids?|kreatur\w*)\b",
    "koerper": r"\b(skin|blood|disease\w*|plague|dancing|medical|doctors?|hospital\w*|radium|jaw|faint\w*|toxic|illness|epidemic\w*)\b",
    "himmel": r"\b(ufos?|sky|signals?|radio|broadcast\w*|meteor\w*|balloons?|aircraft|planes?|flights?|space|tunguska)\b",
}


def _norm(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def mechanismus(hook):
    """Code-Klassifikator: Hook-Text -> einer der 8 Typen (deterministisch, Prioritaet in HOOKS)."""
    h = _norm(hook).lower()
    if not h:
        return "ergebnis"
    for typ, (_, muster) in HOOKS.items():
        if muster and re.search(muster, h, re.I):
            return typ
    return "ergebnis"


def _klasse(text, tabelle):
    t = _norm(text).lower()
    best, punkte = None, 0
    for name, muster in tabelle.items():
        n = len(re.findall(muster, t))
        if n > punkte:
            best, punkte = name, n
    return best


def domaene(*texte):
    return _klasse(" ".join(_norm(x) for x in texte), DOMAENEN)


def familie(*texte):
    return _klasse(" ".join(_norm(x) for x in texte), FAMILIEN)


def _entwuerfe():
    try:
        return json.loads(ENTWUERFE.read_text(encoding="utf-8")) if ENTWUERFE.exists() else {}
    except ValueError:
        return {}


def domaene_konzept(k):
    """Try AI: Domaene einmal aus dem Konzept (Titel, beide Prompts) - dieselbe Eingabe fuer Sperre und Gedaechtnis."""
    return domaene(k.get("titel", ""), k.get("prompt_schlecht", ""), k.get("prompt_gut", ""))


def eintrag(v):
    """Ein posted.json-/Entwurfs-Eintrag mit allen Gedaechtnis-Feldern; fehlende per Code nachklassifiziert."""
    hook, thema, titel = v.get("hook") or "", v.get("thema") or "", v.get("titel") or ""
    stil = v.get("stil") if isinstance(v.get("stil"), dict) else {}
    return {
        "zeit": str(v.get("zeit", "")), "konto": v.get("konto"), "titel": titel, "hook": hook, "thema": thema,
        "mechanismus": v.get("mechanismus") or mechanismus(hook),
        "familie": v.get("familie") or familie(thema, titel, hook),
        "domaene": v.get("domaene") or domaene(thema, titel, hook),
        "quelle": v.get("quelle") or "", "lizenzen": v.get("lizenzen") or [],
        "format": v.get("format") or stil.get("format"), "look": v.get("look") or stil.get("theme"),
        "cover": v.get("cover"), "musik": v.get("musik"), "stimme": v.get("stimme"), "cta_wort": v.get("cta_wort"),
        "frame0_hash": v.get("frame0_hash"), "nachklassifiziert": not v.get("mechanismus"),
    }


def gedaechtnis(konto, n=N_GEDAECHTNIS, posted=None):
    """Die letzten n Eintraege des Kontos, aelteste zuerst. Bei GF_POSTEN=0 inkl. lokaler Entwuerfe."""
    if posted is None:
        p = ROOT / "posted.json"
        posted = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    liste = [v for v in posted.values() if v.get("konto") == konto]
    if os.environ.get("GF_POSTEN", "1") != "1":
        liste += [v for v in _entwuerfe().values() if v.get("konto") == konto]
    return [eintrag(v) for v in sorted(liste, key=lambda v: str(v.get("zeit", "")))[-n:]]


def frisch(e):
    """Jünger als FRIST_H? Ohne lesbaren Zeitstempel ja: unbekanntes Alter lockert keine Sperre."""
    try:
        t = datetime.datetime.fromisoformat(str(e.get("zeit") or ""))
    except ValueError:
        return True
    if t.tzinfo:
        t = t.astimezone().replace(tzinfo=None)
    return datetime.datetime.now() - t <= datetime.timedelta(hours=FRIST_H)


def gesperrte(frueher, feld, n):
    """Werte von `feld` aus den letzten n Posts, die noch sperren."""
    return {e[feld] for e in frueher[-n:] if e.get(feld) and frisch(e)}


def mechanismus_plan(nische, frueher, sprache="en"):
    """Rotation: erlaubte Typen (nicht in den letzten 3; Echoes zahl <= 25 % der letzten 8), der am laengsten
    nicht benutzte zuerst. -> (geordnete Liste erlaubter Typen, gesperrte Typen)."""
    typen = TYP_KANAL.get(nische, list(HOOKS))
    gesperrt = gesperrte(frueher, "mechanismus", SPERRE_MECHANISMUS)
    if nische == "geschichte":
        letzte8 = [e["mechanismus"] for e in frueher[-8:] if frisch(e)]
        if letzte8 and (letzte8.count("zahl") + 1) / (len(letzte8) + 1) > ZAHL_QUOTE_ECHOES:
            gesperrt.add("zahl")
    zuletzt = {t: max([i for i, e in enumerate(frueher) if e["mechanismus"] == t], default=-1) for t in typen}
    erlaubt = sorted((t for t in typen if t not in gesperrt), key=lambda t: (zuletzt[t], typen.index(t)))
    return erlaubt, sorted(gesperrt)


def hook_anweisung(erlaubt, sprache="en", n=1, gesperrt=()):
    """Prompt-Baustein fuer den Autor: genau diese Mechanismen, mit Struktur-Vorlage statt Beispiel-Hook.
    28.12.: gesperrte Typen nennen. Die gelernten Regeln verlangen sonst weiter die gerade gesperrte Zahl."""
    b = BEISPIEL["de" if sprache == "de" else "en"]
    zeilen = [f"- {t}: {HOOKS[t][0]} Pattern: {b[t]}" for t in erlaubt[:max(n, 1)]]
    return ("HOOK MECHANISM (hard rule, checked by code): line 1 MUST use " + ("this mechanism" if n == 1 else
            f"one of these {n} mechanisms, every variant a different one") + ":\n" + "\n".join(zeilen)
            + "\nDo not copy the pattern literally; never reuse an opening from the channel's recent videos."
            + (f"\nBLOCKED for line 1 right now: {', '.join(gesperrt)}. This overrides any learned rule that asks for them."
               + (" Line 1 must not contain any digit, 'hundred', 'thousand', 'million' or 'dozen' (in any language)."
                  if "zahl" in gesperrt else "") if gesperrt else ""))


def sperren(nische, kandidat, frueher):
    """Harte Gedaechtnis-Sperren fuer einen Kandidaten {hook, thema, quelle, domaene, familie}. -> Liste von Gruenden (leer = frei)."""
    import kritiker_check
    gruende = []
    a = kritiker_check.aehnlich(kandidat.get("hook", ""), kandidat.get("thema", ""), frueher)   # alle 15 (Codex 13.12.)
    if a:
        gruende.append(a)
    q = _norm(kandidat.get("quelle")).lower()
    if q and any(_norm(e["quelle"]).lower() == q for e in frueher):
        gruende.append(f"Quelle schon benutzt: {kandidat.get('quelle')}")
    m = kandidat.get("mechanismus") or mechanismus(kandidat.get("hook", ""))
    rotation = [("mechanismus", m, SPERRE_MECHANISMUS, "Hook-Mechanismus")]
    if nische == "ai-tricks":
        rotation.append(("domaene", kandidat.get("domaene"), SPERRE_DOMAENE, "Aufgaben-Domaene"))
    for feld, wert, n, name in rotation:
        if not wert or wert not in {e.get(feld) for e in frueher[-n:]}:
            continue
        grund = f"{name} '{wert}' wie in den letzten {n} Posts"
        if feld == "mechanismus" and kandidat.get("karte"):   # Karten rotieren nach Kategorie, der Wortlaut steht fest
            print(f"  Warnung: {grund}, Themenkarte -> keine Sperre")
        elif wert in gesperrte(frueher, feld, n):
            gruende.append(grund)
        else:
            print(f"  Warnung: {grund}, aber aelter als {FRIST_H} h -> keine Sperre")
    # Themenfamilie rotiert bei der Themenwahl (billig, mit Ausweg), nicht als Sperre nach dem teuren Bau (Review 13.12.)
    return gruende


def entwurf_merken(schluessel, wert):
    """Nur Trockenlauf (GF_POSTEN=0): fertigen Entwurf ins lokale Gedaechtnis (nie in posted.json)."""
    if os.environ.get("GF_POSTEN", "1") == "1":
        return False
    e = _entwuerfe()
    e[schluessel] = wert
    ENTWUERFE.write_text(json.dumps(e, indent=1, ensure_ascii=False), encoding="utf-8")
    return True
