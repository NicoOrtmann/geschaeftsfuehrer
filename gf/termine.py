"""Taktvertrag und reine Bilanz. Ereigniszeiten sind keine Terminbelege."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")
PLAN = (("09:07", "geschichte"), ("10:37", "ai-tricks"), ("12:07", "geschichte"),
        ("13:37", "ai-tricks"), ("15:07", "geschichte"), ("16:37", "ai-tricks"),
        ("18:07", "geschichte"), ("19:37", "ai-tricks"))


def termin_id(geplant, kanal):
    """Erfordert die Berliner Ortszeit mit gültigem Offset, auch in der doppelten Stunde."""
    t = datetime.fromisoformat(geplant)
    utc = t.astimezone(timezone.utc)
    if (t.tzinfo is None or t.utcoffset() != utc.astimezone(BERLIN).utcoffset()
            or t.second or t.microsecond or kanal not in {"geschichte", "ai-tricks"}):
        raise ValueError("kein eindeutiger Berliner Termin")
    return f"{utc.isoformat(timespec='minutes')}|{kanal}"


def tagesplan(tag):
    return {termin_id(datetime.fromisoformat(f"{tag}T{uhr}").replace(
        tzinfo=BERLIN).isoformat(), kanal): uhr == "18:07" for uhr, kanal in PLAN}


def dispatch(kanal, geplant, lauf, versuch):
    daten = dict(geplant=geplant or None, lauf_id=lauf, versuch=versuch, termin_id=None)
    try:
        daten["termin_id"] = termin_id(geplant, kanal)
    except (ValueError, TypeError):
        pass
    return daten


def status(z):
    if z["ereignis"] == "fehler":
        return "Fehler"
    post = str(z.get("post", "")).lower()
    if post.startswith("gepostet"):
        return "öffentlich bestätigt" if z.get("oeffentlich_bestaetigt") is True and z.get("plattform_beleg") else "gemeldet"
    if "tageslimit" in post:
        return "Limit"
    if post.startswith("posten aus"):
        return "Test"
    if z.get("sperrt") or post.startswith(("gesperrt", "duplikat", "ausgelassen")):
        return "gesperrt"
    return "unbekannt"


def bilanz(plan, ereignisse):
    """plan = {Termin-ID: Reserve?}. Gleicher Versuch mit abweichenden Daten bleibt offen."""
    konflikte, unklar = set(), 0
    versuche, laufziel = {}, {}
    for z in ereignisse:
        if z.get("ereignis") not in {"video", "fehler"}:
            continue
        tid, lauf, nr = z.get("termin_id"), z.get("lauf_id"), z.get("versuch")
        try:
            soll = termin_id(z.get("geplant"), z.get("nische"))
        except (ValueError, TypeError):
            soll = None
        if not isinstance(tid, str) or tid != soll or tid not in plan or not isinstance(lauf, str) or not lauf.strip() or type(nr) is not int or nr < 1:
            unklar += 1
            if isinstance(tid, str) and tid in plan:
                konflikte.add(tid)
            if soll in plan:
                konflikte.add(soll)
            continue
        vorher = laufziel.setdefault(lauf, tid)
        if vorher != tid:
            konflikte.update([tid, vorher])
        if versuche.setdefault((lauf, nr), z) != z:
            konflikte.add(tid)
    je_termin = defaultdict(list)
    for z in versuche.values():
        je_termin[z["termin_id"]].append(status(z))
    regulaer, reserve = Counter(), Counter()
    for tid, extra in plan.items():
        werte = je_termin[tid]
        ergebnis = "unbekannt"
        if werte and tid not in konflikte and "unbekannt" not in werte:
            enden = set(werte) - {"Fehler"}
            if not enden:
                ergebnis = "Fehler"
            elif len(enden) == 1:
                ergebnis = enden.pop()
            elif enden == {"gemeldet", "öffentlich bestätigt"}:
                ergebnis = "öffentlich bestätigt"
        (reserve if extra else regulaer)[ergebnis] += 1
    n = sum(regulaer.values())
    quote = None
    if n and not (unklar or konflikte or regulaer["unbekannt"] or reserve["unbekannt"]):
        faellig = n - regulaer["Limit"]   # erreichtes Tageslimit ist kein Ausfall
        quote = (regulaer["Fehler"] + regulaer["gesperrt"]) / faellig if faellig else 0.0
    return dict(regulaer=regulaer, reserve=reserve, versuche=len(versuche), unzugeordnet=unklar,
                konflikte=len(konflikte), ausfallquote=quote)


def bericht(b):
    def zahlen(gruppe):
        return ", ".join(f"{n} {name}" for name, n in sorted(gruppe.items())) or "keine"
    q = b["ausfallquote"]
    anteil = "Terminquote offen" if q is None else f"Reguläre Ausfälle {q:.0%}"
    return (f"{sum(b['regulaer'].values())} reguläre Termine ({zahlen(b['regulaer'])}). "
            f"Reserve ({zahlen(b['reserve'])}). {b['versuche']} Versuche mit ID, "
            f"{b['unzugeordnet']} Ereignisse ohne Zuordnung, {b['konflikte']} Konflikte. {anteil}.")
