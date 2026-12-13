"""Zahlen-Schleife (taeglich): holt die echten TikTok-Zahlen aller Videos beider Konten ueber Zernio,
bewertet sie und schreibt
  zahlen.json   - jede Zeile ein Video mit Views, Likes, Halte-Quote nach 1 s / 3 s, Sehdauer, Stil
  gewinner.json - je Abteilung: Lagebild (Text fuer alle Rollen), beste/schwaechste Hooks, Stil-Wertung
  regeln/<nische>.md - vom LLM aus den Zahlen neu geschriebene Regeln (ab 4 Videos)
gehirn.system_prompt() gibt Lagebild + Regeln jeder Rolle mit, tryai_tricks.stil_waehlen() bevorzugt Stile mit besseren Zahlen.
Aufruf: python gf/gf.py lernen   (Cloud: taeglich vor dem Tagesplan)
"""
import datetime, json, pathlib, statistics
import post

ROOT = pathlib.Path(__file__).parent
KONTEN = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
KONTO_NISCHE = {k["accountId"]: k["nischen"][0] for k in KONTEN.values()}
MIN_VIEWS = 50          # darunter ist ein Video noch zu frisch/zu klein fuer ein Urteil
MIN_REIF = 8            # S2 13.12.: Regeln und Top/Flop erst ab 8 reifen Videos je Abteilung (vorher 4 bzw. 6)
REIF_TAGE = 2           # S2: ein Video gilt erst nach 2 Tagen als reif (Views laufen in den ersten Tagen noch hoch)


def _kurve(r, s):
    """Anteil der Zuschauer, die nach s Sekunden noch da sind (Kurve hat mal 1-s-, mal 2-s-Schritte)."""
    if not isinstance(r, dict) or not r:
        return None
    p = sorted((float(k), float(v)) for k, v in r.items())
    for (a, va), (b, vb) in zip(p, p[1:]):
        if a <= s <= b:
            return va + (vb - va) * (s - a) / (b - a) if b > a else va
    return p[-1][1] if s > p[-1][0] else None


def holen(tage=60):
    ab = f"{datetime.date.today() - datetime.timedelta(days=tage)}"
    alle, seite = [], 1
    while seite <= 10:
        st, d = post.api("GET", f"/analytics?platform=tiktok&fromDate={ab}&limit=40&page={seite}&view=full&source=all")
        if st != 200:
            # S1: nie mit leeren/halben Daten weitermachen -> zahlen.json bleibt unveraendert (vorher: 401 loeschte alle Zahlen)
            raise RuntimeError(f"Zernio-Statistik {st}: {str(d)[:200]}")
        alle += d.get("posts") or []
        if seite >= ((d.get("pagination") or {}).get("pages") or 1):
            break
        seite += 1
    return alle


def unsere_posts():
    """Zernio-Post-ID -> Ordner unserer Pipeline (fuer Titel, Hook, Stil). posted.json speichert die Post-ID aus POST /posts;
    die Analytics liefern sie als 'latePostId' (ihr '_id' ist eine eigene Analytics-ID). S2 13.12.: vorher 0 von 32 zugeordnet."""
    posted = json.loads(post.POSTED.read_text(encoding="utf-8")) if post.POSTED.exists() else {}
    return {(v.get("antwort") or {}).get("_id"): (ROOT / o, v) for o, v in posted.items() if (v.get("antwort") or {}).get("_id")}


def zeilen():
    ordner_von = unsere_posts()
    raus = []
    for p in holen():
        a = p.get("analytics") or {}
        plat = (p.get("platforms") or [{}])[0]
        konto = plat.get("accountId")
        views = a.get("views") or 0
        o, info = ordner_von.get(p.get("latePostId")) or ordner_von.get(p.get("_id")) or (None, {})
        s = {"titel": info.get("titel"), "zeilen": [info.get("hook")] if info.get("hook") else [], "stil": info.get("stil")}
        if o and (o / "script.json").exists():
            s = json.loads((o / "script.json").read_text(encoding="utf-8"))
        r = a.get("retentionCurve")
        dauer = a.get("videoDurationSeconds") or 0
        raus.append({
            "id": p.get("_id"), "datum": (p.get("publishedAt") or "")[:10], "konto": plat.get("accountUsername"),
            "nische": (o.parent.name if o else None) or KONTO_NISCHE.get(konto),
            "titel": s.get("titel") or (p.get("content") or "")[:70],
            "hook": (s.get("zeilen") or [""])[0] or (p.get("content") or "")[:80],
            "stil": s.get("stil"), "eigen": bool(o),
            "views": views, "likes": a.get("likes") or 0, "kommentare": a.get("comments") or 0,
            "shares": a.get("shares") or 0, "saves": a.get("saves") or 0, "follows": a.get("follows") or 0,
            "like_quote": round((a.get("likes") or 0) / views, 4) if views else None,
            "halt_1s": _kurve(r, 1), "halt_3s": _kurve(r, 3),
            "halt_ende": _kurve(r, max(dauer - 1, 0)) if dauer else None,
            "abschluss": a.get("completionRate"), "post_id": p.get("latePostId"),
            "mechanismus": info.get("mechanismus"),
            "sehdauer_s": round((a.get("igReelsAvgWatchTime") or 0) / 1000, 1), "dauer_s": round(dauer, 1),
            "anteil_de": ((a.get("audienceCountries") or {}).get("DE")),
            "url": p.get("platformPostUrl"),
        })
    return raus


def punkte(z):
    """Ein Wert pro Video: Halten in den ersten 3 s zaehlt am meisten (da verlieren wir die Leute), dann Likes."""
    return (z["halt_3s"] or 0) * 0.6 + min((z["like_quote"] or 0) * 10, 1) * 0.3 + min(z["sehdauer_s"] / max(z["dauer_s"], 1), 1) * 0.1


def abschluss(z):
    """Anteil, der bis zum Ende schaut: completionRate (Zernio), sonst Retention am Ende, sonst Sehdauer/Dauer."""
    for w in (z.get("abschluss"), z.get("halt_ende")):
        if isinstance(w, (int, float)):
            w = float(w) / 100 if w > 1 else float(w)   # Zernio-Doku: completionRate 0-1; Prozentwerte abfangen
            return max(0.0, min(w, 1.0))
    d = z.get("dauer_s") or 0
    return max(0.0, min((z.get("sehdauer_s") or 0) / d, 1.0)) if d else 0.0


def wert(z, max_views):
    """S2 13.12.: Gewichtung Views + Abschluss je zur Haelfte (Views logarithmisch auf das beste Video der Abteilung normiert)."""
    import math
    v = math.log10(1 + (z.get("views") or 0)) / math.log10(1 + max(max_views, 1))
    return round(0.5 * v + 0.5 * abschluss(z), 4)


def rang(z):
    """Top/Flop-Sortierung (auch kalibrieren.py). S2: Views + Abschluss statt nur Views; max_views kommt aus z['_max'], sonst Views."""
    return (wert(z, z.get("_max") or z.get("views") or 1), z.get("views") or 0)


def sortiert(liste):
    """Beste zuerst nach rang(); '_max' = beste Views dieser Liste (Kopien, Eingabe bleibt unveraendert)."""
    m = max([z.get("views") or 0 for z in liste] or [1])
    return sorted((dict(z, _max=m) for z in liste), key=rang, reverse=True)


def reif(liste, heute=None):
    """Reif = genug Views und aelter als REIF_TAGE; setzt '_max' (beste Views der Liste) fuer rang()."""
    heute = heute or datetime.date.today()
    raus = []
    for z in liste:
        try:
            alt = (heute - datetime.date.fromisoformat(z.get("datum") or "")).days >= REIF_TAGE
        except ValueError:
            alt = True
        if (z.get("views") or 0) >= MIN_VIEWS and alt:
            raus.append(z)
    m = max([z.get("views") or 0 for z in raus] or [1])
    for z in raus:
        z["_max"] = m
    return raus


def med(werte):
    w = [x for x in werte if isinstance(x, (int, float))]
    return statistics.median(w) if w else None


def lagebild(liste):
    reif = [z for z in liste if z["views"] >= MIN_VIEWS]
    if not reif:
        return ""
    h1, h3, lq = med(z["halt_1s"] for z in reif), med(z["halt_3s"] for z in reif), med(z["like_quote"] for z in reif)
    sd, du, de = med(z["sehdauer_s"] for z in reif), med(z["dauer_s"] for z in reif), med(z["anteil_de"] for z in reif)
    t = (f"REAL NUMBERS of your last {len(reif)} videos (median): {int(med(z['views'] for z in reif))} views, "
         f"like rate {lq * 100:.1f}%, ")
    if h1 is not None and h3 is not None:
        t += f"viewers still watching after 1 s: {h1 * 100:.0f}%, after 3 s: {h3 * 100:.0f}%, "
    t += f"average watch time {sd:.1f} s of {du:.0f} s."
    if de is not None:
        t += f" {de * 100:.0f}% of viewers are from Germany."
    probleme = []
    if h1 is not None and h1 < 0.6:
        probleme.append("most viewers swipe away in the FIRST SECOND: frame 1 must already show a bold, readable, surprising "
                        "statement or image - no intro, no logo, no slow fade-in, the voice starts at 0.0 s with the hook")
    if h3 is not None and h3 < 0.35:
        probleme.append("the first 3 seconds do not create enough curiosity: open with the payoff or a bold claim, cut every warm-up word")
    if lq is not None and lq < 0.03:
        probleme.append("too few likes: give viewers a reason (a surprising result they want to save, a clear question to answer)")
    if sd and du and sd / du < 0.25:
        probleme.append("videos are far longer than people watch: shorter scripts, faster pacing")
    if probleme:
        t += " Biggest problems right now: " + "; ".join(probleme) + "."
    return t


def stil_wertung(liste):
    """Try AI: welche Stil-Merkmale halten die Leute besser? Nur mit genug Daten (je Wert >= 2 Videos)."""
    w = {}
    for z in liste:
        if z["views"] < MIN_VIEWS or not isinstance(z.get("stil"), dict):
            continue
        for k, v in z["stil"].items():
            w.setdefault(k, {}).setdefault(v, []).append(punkte(z))
    return {k: {v: round(statistics.mean(p), 3) for v, p in werte.items() if len(p) >= 2} for k, werte in w.items()}


def main():
    alle = zeilen()
    (ROOT / "zahlen.json").write_text(json.dumps({"stand": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "videos": alle},
                                                 indent=1, ensure_ascii=False), encoding="utf-8")
    daten = {}
    for z in alle:
        if z["nische"]:
            daten.setdefault(z["nische"], []).append(z)
    gewinner = {}
    for nische, liste in daten.items():
        reif_l = sorted(reif(liste), key=rang, reverse=True)
        fmt = lambda z: (f"{z['titel']} | hook: {z['hook']} | {z['views']} views, watched to the end: "
                         f"{round(abschluss(z) * 100)}%, kept after 3 s: {round((z['halt_3s'] or 0) * 100)}%")
        genug = len(reif_l) >= MIN_REIF
        gewinner[nische] = {"lage": lagebild(liste), "top": [fmt(z) for z in reif_l[:3]] if genug else [],
                            "flop": [fmt(z) for z in reif_l[-3:]] if genug else [],
                            "reif": len(reif_l), "zugeordnet": sum(1 for z in liste if z.get("eigen")),
                            "median_views": med(z["views"] for z in liste), "anzahl": len(liste), "stil": stil_wertung(liste)}
        print(f"[{nische}] {len(liste)} Videos | {gewinner[nische]['lage'][:300]}")
    (ROOT / "gewinner.json").write_text(json.dumps(gewinner, indent=1, ensure_ascii=False), encoding="utf-8")
    return daten


def regeln_neu(daten):
    """FreeLLMAPI schreibt seine Regeln aus den Zahlen neu (ab 4 reifen Videos), gilt ab dem naechsten Video."""
    import auto, gehirn
    (ROOT / "regeln").mkdir(exist_ok=True)
    for nische, liste in daten.items():
        reif_l = reif(liste)
        if len(reif_l) < MIN_REIF or nische not in auto.NICHEN:
            print(f"[{nische}] Regeln unveraendert: {len(reif_l)} reife Videos (mind. {MIN_REIF})")
            continue
        alt = gehirn.regeln(nische)
        tabelle = "\n".join(f"{z['views']} views | likes {z['likes']} | kept 1s {round((z['halt_1s'] or 0) * 100)}% | "
                            f"kept 3s {round((z['halt_3s'] or 0) * 100)}% | watched {z['sehdauer_s']}s of {z['dauer_s']}s | "
                            f"{z['titel']} | hook: {z['hook']}" for z in sorted(reif_l, key=rang, reverse=True))
        prompt = ("You run this TikTok channel alone. Below are your videos with their REAL numbers, best first. "
                  "Compare the best and the worst: what do the winners do differently in the first seconds (hook type, wording, "
                  "topic, length)? Rewrite your rule list: max 10 short, concrete, testable rules for the next videos. "
                  "Keep rules the data supports, drop rules it contradicts, never invent numbers.\n\n"
                  f"Current rules:\n{alt or '(none yet)'}\n\nData:\n{tabelle}\n\nReturn ONLY the rules as a markdown bullet list.")
        try:
            neu = auto.llm(prompt, system=gehirn.system_prompt(nische, dict(auto.NICHEN[nische], _nische=nische)), model="auto:smart")
            neu = "\n".join(z for z in neu.splitlines() if z.strip().startswith(("-", "*")))[:2500]
            if neu:
                f = ROOT / "regeln" / f"{nische}.md"
                if f.exists():
                    f.with_suffix(f".bak-{datetime.date.today()}.md").write_text(alt, encoding="utf-8")
                f.write_text(neu, encoding="utf-8")
                print(f"[{nische}] Regeln neu geschrieben ({len(neu.splitlines())} Regeln)")
        except Exception as e:
            print(f"[{nische}] Regeln nicht aktualisiert: {e}")


if __name__ == "__main__":
    import sys
    d = main()
    if "--nur-zahlen" not in sys.argv:
        regeln_neu(d)
