"""S2 13.12. (Codex-Abnahme, Titel-Trick): Die zentrale Behauptung eines Themas ('Artikeltitel: Hook') muss im Quelltext
an einer konkreten Stelle stehen - vor dem Autor. Ein richtiger Artikeltitel plus drei allgemeine Fakten zum Ort reichen nicht
('Eel River (California): ... 14-foot eel with a human face').

Ablauf: 1. Code sucht Belegstellen (Satzfenster) mit den Kernwoertern und ALLEN Zahlen der Behauptung, Woerter des Artikelnamens
zaehlen nicht. 2. Reicht das nicht (Umschreibung), darf ein Pruef-Modell woertliche Zitate nennen; Code prueft, dass jedes Zitat
wirklich im Quelltext steht, alle Zahlen der Behauptung enthaelt und mindestens ein Kernwort trifft. Sonst: nicht belegt.
Dazu: Faktenblatt-Eintraege mit Zahlen, die nicht im Quelltext stehen, fliegen raus; jeder Fakt bekommt seine Belegstelle."""
import re

STOP = {"the", "and", "for", "with", "from", "that", "this", "these", "those", "their", "there", "where", "when", "which",
        "what", "who", "whom", "why", "how", "into", "onto", "over", "under", "after", "before", "about", "were", "was", "are",
        "is", "been", "being", "have", "has", "had", "they", "them", "then", "than", "its", "his", "her", "him", "she", "he",
        "but", "not", "yet", "all", "any", "one", "only", "just", "also", "very", "more", "most", "some", "such", "out", "off",
        "our", "your", "you", "can", "could", "would", "should", "will", "did", "does", "made", "make", "got", "get", "like",
        "still", "ever", "never", "even", "every", "each", "while", "until", "because", "though", "nobody", "someone", "something",
        "thing", "things", "people", "man", "men", "woman", "women", "found", "find", "year", "years", "day", "days", "time",
        "times", "way", "real", "true", "story", "strange", "mystery", "mysterious", "secret", "shocking", "insane", "creepy",
        "weird", "really", "actually", "inside", "near", "next", "first", "last", "here", "through", "across", "around"}
ZAHLWORT = {"two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
            "ten": "10", "eleven": "11", "twelve": "12", "twenty": "20", "hundred": "100", "thousand": "1000"}


# Live-Probe 13.12. (MV Joyita: 'vanished' vs. 'disappeared'): wenige Synonymgruppen, Stamm -> gemeinsamer Schluessel
SYNONYME = [("vanish", "disappear", "mis", "verschwand", "verschwund"),
            ("ship", "vessel", "boat", "brigantin", "schooner", "steamer", "schiff"),
            ("kil", "died", "die", "dead", "death", "slain", "slaughter", "tot", "tod"),
            ("passenger", "passagier"), ("sailor", "crew", "seam", "matros"),
            ("child", "kid", "kinder"), ("bodi", "body", "corps", "leich")]
def _syn(w):
    """Synonym-Schluessel: kurze Eintraege (< 4) nur exakt, laengere als Praefix ('disappe' -> 'disappear'-Gruppe)."""
    for g in SYNONYME:
        for s in g:
            if w == s or (len(s) >= 4 and (w.startswith(s) or (len(w) >= 6 and s.startswith(w)))):
                return g[0]
    return w


# Codex 13.12. (49dcf18): "The report explicitly rejects the story that 113 victims had their throats torn out" bestand das
# Code-Tor ueber Wortueberschneidung. Dementi, Zweifel oder Geruecht im Belegfenster -> Code entscheidet nie positiv,
# das Pruefmodell muss urteilen, und seine Zitate duerfen die Behauptung nicht ihrerseits dementieren.
DEMENTI = re.compile(
    r"\b(reject\w*|refut\w*|debunk\w*|den(y|ies|ied|ial)|dismiss\w*|disprov\w*|contradict\w*|false(ly)?|untrue|myths?|"
    r"hoax\w*|fabricat\w*|unfounded|baseless|apocryphal|legend(s|ary)?|rumou?rs?|alleged(ly)?|purported(ly)?|supposed(ly)?|"
    r"dubious|doubt\w*|disputed|unverified|unconfirmed|no (evidence|proof|record|source)|not (true|confirmed|supported|verified)|"
    r"never (happened|occurred|existed)|there is no|is no longer believed|widerleg\w*|dementi\w*|falsch|geruecht\w*|gerücht\w*|"
    r"angeblich\w*|legende|mythos|kein beleg|nicht belegt)\b", re.I)


def dementi(text):
    m = DEMENTI.search(str(text or ""))
    return m.group(0) if m else None


def polaritaet_passt(behauptung, stelle):
    """Die Stelle traegt die Behauptung nur, wenn sie nicht dementiert/anzweifelt, was die Behauptung als Tatsache sagt.
    Ist die Behauptung selbst ein Dementi ('... was a myth'), darf auch die Stelle eines enthalten."""
    return bool(dementi(behauptung)) or not dementi(stelle)


def kernaussage(thema):
    """Teil nach dem ersten Doppelpunkt ('Artikeltitel: Hook'), sonst das ganze Thema."""
    name, sep, hook = str(thema or "").partition(":")
    return hook.strip() if sep and hook.strip() else str(thema or "").strip()


def stamm(w):
    w = w.lower()
    for s in ("ings", "ing", "edly", "ers", "ed", "er", "es", "ly", "s"):
        if len(w) - len(s) >= 3 and w.endswith(s):
            w = w[: -len(s)]
            break
    if len(w) >= 4 and w[-1] == w[-2] and w[-1] not in "aeiou":
        w = w[:-1]
    if len(w) >= 4 and w.endswith("e"):
        w = w[:-1]
    return _syn(w[:7])


def zahlen(text):
    """Zahlen als Ziffernfolge ohne Tausendertrenner ('1,600' -> '1600', '14-foot' -> '14'); Jahreszahlen eingeschlossen.
    Ausgeschriebene kleine Zahlen nur, wenn sie allein stehen (nicht 'one of')."""
    t = str(text or "")
    raus = {re.sub(r"[,.](?=\d{3}\b)", "", m) for m in re.findall(r"\d[\d,.]*\d|\d", t)}
    raus = {z.rstrip(".,") for z in raus if z.rstrip(".,")}
    return raus


def _ganz(text):
    """Zahlen inkl. ausgeschriebener ('fourteen' bleibt aussen vor, nur haeufige)."""
    z = zahlen(text)
    for w, d in ZAHLWORT.items():
        if re.search(r"\b" + w + r"\b", str(text).lower()):
            z.add(d)
    return z


def _ohne_titel(text, titel):
    """Den Artikelnamen als Wortgruppe aus einem Text entfernen ('Eel River' zaehlt nie als Beleg fuer 'eel')."""
    name = re.sub(r"\s*\(.*?\)", "", str(titel or "")).strip()
    return re.sub(r"(?i)\b" + re.escape(name) + r"\b", " ", str(text)) if name else str(text)


OHNE_CREW_ROH = "zzohnecrew"   # Marker: nur die Woerter unten im Zitat tragen ihn (nicht 'desert' = Wueste, 'deserter')
OHNE_CREW_WORT = re.compile(r"\b(deserted|abandoned|unmanned|crewless)\b", re.I)


ZITAT_VERNEINT = re.compile(r"\b(without|no|not|never|none|nobody|nothing|nowhere|unsolved|unknown|unexplained|unidentified|"
                            r"missing|vanished|disappeared|n't)\b|n't\b", re.I)


def _staemme_z(zitat, titel):
    return _staemme(_ohne_titel(zitat, titel)) | ({stamm(OHNE_CREW_ROH)} if OHNE_CREW_WORT.search(str(zitat)) else set())


def kernwoerter(thema, titel="", zitatpfad=False):
    """Kernwoerter der Behauptung. Codex 13.12.: Woerter, die auch im Artikelnamen stehen ('eel' bei 'Eel River'), bleiben
    Kernwoerter - sie zaehlen aber nur, wo sie ausserhalb des Artikelnamens im Quelltext stehen."""
    k = kernaussage(thema).lower()
    # Codex 13.12. (9092ffb): "found adrift without its crew" ist durch das woertliche Zitat "found adrift and deserted"
    # belegt. Ersatz-Pruefung 13.12. (d1e8ad1): die Umdeutung erzeugte im reinen Code-Pfad Falsch-Positive (Wueste,
    # Deserteur, "no sailors survived") -> nur im Zitat-Pfad (Pruefmodell + woertliches Zitat), nur fuer "crew".
    if zitatpfad:
        k = re.sub(r"\b(without|with no)\s+(its |the |a |any )?crew\b|\bno crew( aboard)?\b", f" {OHNE_CREW_ROH} ", k)
    woerter = [w for w in re.findall(r"[a-zäöüé]{3,}", k) if w not in STOP and w not in ZAHLWORT]
    return list(dict.fromkeys(stamm(w) for w in woerter))


def saetze(text, *, abkuerzungen_schuetzen=False):
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    teile = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", t) if s]
    if not abkuerzungen_schuetzen:
        return teile
    zusammen = []
    for teil in teile:
        vorher = zusammen[-1] if zusammen else ""
        kurzform = re.search(
            r"\b(?:[A-Z][A-Za-z]{0,3}|(?:[A-Za-z]\.)+[A-Za-z]|etc|vs|vol|pp)\.$", vorher
        )
        vor_zahl = teil[0].isdigit() and re.search(r"\b[A-Za-z]{1,4}\.$", vorher)
        if kurzform or vor_zahl:
            zusammen[-1] += " " + teil
        else:
            zusammen.append(teil)
    return zusammen


def _staemme(text):
    return {stamm(w) for w in re.findall(r"[a-zäöüé]{3,}", str(text).lower())}


def belegstellen(thema, titel, text, n=3):
    """Beste Satzfenster (1-2 Saetze) fuer die Kernaussage: [{zitat, treffer, kern, zahlen_ok}] absteigend."""
    kern, soll = kernwoerter(thema, titel), _ganz(kernaussage(thema))
    s = saetze(text)
    raus = []
    for i in range(len(s)):
        fenster = " ".join(s[i:i + 2])
        st = _staemme(_ohne_titel(fenster, titel))
        treffer = [k for k in kern if k in st]
        raus.append({"zitat": fenster, "treffer": treffer, "kern": kern,
                     "zahlen_ok": soll <= _ganz(fenster)})
    raus.sort(key=lambda r: (r["zahlen_ok"], len(r["treffer"])), reverse=True)
    return raus[:n]


def mindest_treffer(kern):
    """Codex 13.12.: 'foot, human, fac' (3 von 5) trugen eine Aal-Behauptung an einem Satz ueber ein Boot mit aufgemaltem
    Gesicht -> Code-Pfad braucht 2/3 der Kernwoerter (mind. 2); knappere Faelle gehen ueber woertliche Zitate."""
    return max(2, -(-2 * len(kern) // 3)) if len(kern) >= 2 else len(kern)


def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t).lower()).strip()


def zitat_gueltig(zitat, thema, titel, text, einzeln=True):
    """Zitat steht woertlich im Quelltext und trifft mindestens ein Kernwort; einzeln=True: enthaelt zusaetzlich alle Zahlen."""
    z = _norm(zitat)
    quelle = _norm(text)
    # Modelle kuerzen Zitate mit '...' (Entwurf 13.12., Max Headroom): jedes Teilstueck >= 15 Zeichen muss woertlich drinstehen
    teile = [_norm(t) for t in re.split(r"\s*(?:\.\.\.|…|\[\.\.\.\])\s*", str(zitat))]
    teile = [t for t in teile if t]
    if len(z) < 30:
        return False, "Zitat zu kurz"
    if not teile or any(len(t) < 15 or t not in quelle for t in teile):
        return False, "Zitat steht nicht woertlich in der Quelle"
    if einzeln and not _ganz(kernaussage(thema)) <= _ganz(zitat):
        return False, f"Zahlen {sorted(_ganz(kernaussage(thema)) - _ganz(zitat))} fehlen im Zitat"
    kern = kernwoerter(thema, titel, zitatpfad=True)
    if kern and not (set(kern) & _staemme_z(zitat, titel)):
        return False, "kein Kernwort der Behauptung im Zitat"
    return True, ""


def pruefe_hook(thema, titel, text, pruefer=None, *, nur_zitatpfad=False):
    """-> {ok, methode, grund, belege: [zitat]}. pruefer(kern, titel, text) -> {"belegt": bool, "zitate": [...]} (LLM, optional)."""
    kern = kernwoerter(thema, titel)
    best = belegstellen(thema, titel, text, n=3)
    behauptung = kernaussage(thema)
    # Ersatz-Pruefung 13.12. (d1e8ad1): Wortueberschneidung kennt keine Verneinung ("without its crew" traf "sailors",
    # "no sailors survived" traf "many survived") -> verneinte Behauptung entscheidet nie der Code allein, das Pruefmodell urteilt
    verneint = bool(re.search(r"\b(without|no|not|never|none|nobody|nothing|nowhere)\b", behauptung, re.I))
    if nur_zitatpfad:
        grund = "Umformulierter Hook braucht das Pruefmodell und woertliche Belege"
    elif best and best[0]["zahlen_ok"] and kern and len(best[0]["treffer"]) >= mindest_treffer(kern) and verneint:
        grund = "Behauptung mit Verneinung -> Pruefmodell urteilt"
    elif best and best[0]["zahlen_ok"] and kern and len(best[0]["treffer"]) >= mindest_treffer(kern):
        if polaritaet_passt(behauptung, best[0]["zitat"]):
            return {"ok": True, "methode": "code", "grund": f"Kernwoerter {best[0]['treffer']} von {kern}",
                    "belege": [best[0]["zitat"]]}
        grund = f"Stelle mit Kernwoertern enthaelt ein Dementi/Zweifel ('{dementi(best[0]['zitat'])}') -> Pruefmodell urteilt"
    else:
        grund = (f"keine Stelle mit Kernwoertern {kern} und Zahlen {sorted(_ganz(behauptung))}" if kern
                 else "Behauptung ohne eigene Kernwoerter (nur Artikelname)")
    if not pruefer or not kern:
        return {"ok": False, "methode": "code", "grund": grund, "belege": []}
    try:
        r = pruefer(kernaussage(thema), titel, text) or {}
    except Exception as e:
        return {"ok": False, "methode": "pruefer", "grund": f"{grund}; Pruefer ausgefallen: {str(e)[:80]}", "belege": []}
    zitate = [str(z) for z in (r.get("zitate") or []) if str(z).strip()] if isinstance(r, dict) else []
    gut, abgelehnt = [], []
    for z in zitate[:4]:
        ok, warum = zitat_gueltig(z, thema, titel, text, einzeln=False)
        if ok and not polaritaet_passt(behauptung, _umgebung(z, text)):
            ok, warum = False, f"Zitat/Umgebung dementiert die Behauptung ('{dementi(_umgebung(z, text))}')"
        (gut if ok else abgelehnt).append(z if ok else f"{z[:60]}... ({warum})")
    # gemeinsam: jede Zahl der Behauptung steht in einem gueltigen Zitat MIT Kernwort, zusammen >= 2 Kernwoerter (bzw. alle)
    soll = _ganz(kernaussage(thema))
    kern = kernwoerter(thema, titel, zitatpfad=True)
    zahlen_da = set().union(*[_ganz(z) for z in gut if set(kern) & _staemme_z(z, titel)]) if gut else set()
    kern_da = set(kern) & set().union(*[_staemme_z(z, titel) for z in gut]) if gut else set()
    gemeinsam = soll <= zahlen_da and len(kern_da) >= min(2, len(kern))
    if stamm(OHNE_CREW_ROH) in kern:   # die verneinte Aussage selbst muss belegt sein, nicht nur Schiff + adrift
        gemeinsam = gemeinsam and stamm(OHNE_CREW_ROH) in kern_da
    elif verneint:   # Ersatz-Pruefung 29e008c: verneinte Behauptung braucht ein Zitat, das selbst verneint
        gemeinsam = gemeinsam and any(ZITAT_VERNEINT.search(z) for z in gut)
    if isinstance(r, dict) and r.get("belegt") is True and gut and gemeinsam:
        return {"ok": True, "methode": "pruefer+code", "grund": f"woertliche Zitate geprueft, Kernwoerter {sorted(kern_da)}",
                "belege": gut}
    if gut and not gemeinsam:
        abgelehnt.append(f"Zitate zusammen: Zahlen {sorted(soll - zahlen_da)} fehlen oder nur Kernwoerter {sorted(kern_da)}")
    return {"ok": False, "methode": "pruefer+code",
            "grund": f"{grund}; Pruefer: belegt={r.get('belegt') if isinstance(r, dict) else None}, "
                     f"Zitate ungueltig: {abgelehnt[:2]}", "belege": []}


def _umgebung(zitat, text):
    """Der Satz um ein Zitat im Quelltext (Dementi steht oft direkt davor: 'The report rejects the story that ...')."""
    z = _norm(zitat)
    for s in saetze(text):
        if z[:40] and z[:40] in _norm(s):
            return s
    return str(zitat)


def fakten_belegen(fakten, text):
    """Fakten mit Zahlen, die nicht im Quelltext stehen, fallen weg; jeder Fakt bekommt seine beste Belegstelle (oder None).
    -> (behalten [(fakt, zitat|None)], verworfen [fakt])."""
    quell_zahlen = _ganz(text)
    s = saetze(text)
    behalten, weg = [], []
    for f in fakten:
        f = str(f).strip()
        if not f:
            continue
        if not zahlen(f) <= quell_zahlen:
            weg.append(f)
            continue
        st = _staemme(f) - {stamm(w) for w in STOP}
        bester = max(s, key=lambda x: (zahlen(f) <= _ganz(x), len(st & _staemme(x))), default=None)
        noetig = 1 if zahlen(f) else 2   # Zahl im selben Satz ist schon ein starker Anker
        ok = (bester is not None and len(st & _staemme(bester)) >= noetig and zahlen(f) <= _ganz(bester)
              and polaritaet_passt(f, bester))
        behalten.append((f, bester if ok else None))
    return behalten, weg


def quelle_teil(quelle, n):
    """Wie quelle[:n], aber Faktenblatt und Belege bleiben ganz; gekuerzt wird nur der Quelltext (Marker bleiben intakt)."""
    if len(quelle) <= n or "<<QUELLTEXT>>" not in quelle:
        return quelle[:n] if "<<QUELLTEXT>>" not in quelle else quelle
    kopf, _, rest = quelle.partition("<<QUELLTEXT>>")
    koerper = rest.split("<</QUELLTEXT>>")[0]
    platz = max(n - len(kopf) - 30, 0)
    return kopf + "<<QUELLTEXT>>" + koerper[:platz] + "\n<</QUELLTEXT>>"


def quelltext(quelle):
    """Belegbarer Text aus einer quelle_bauen()-Quelle: roher Quelltext + woertliche Hook-Belege (keine LLM-Fakten)."""
    roh = quelle.split("<<QUELLTEXT>>", 1)[1].split("<</QUELLTEXT>>")[0] if "<<QUELLTEXT>>" in quelle else quelle
    roh = roh.replace("SOURCE TEXT:", " ")
    belege = re.findall(r'^- "(.*)"$', quelle.split("FACT SHEET:")[0], flags=re.M) if "HOOK EVIDENCE" in quelle else []
    return roh + " " + " ".join(belege)
