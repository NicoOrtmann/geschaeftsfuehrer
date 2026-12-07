"""Lernschleife: holt die Views der geposteten Videos (Zernio) und schreibt gewinner.json.
auto.py nimmt daraus die besten/schlechtesten Titel als Vorbild bzw. Warnung in den Prompt.
Laeuft woechentlich (Aufgabe 'AutoShorts Lernen'). Aufruf: py -3.12 lernen.py
HINWEIS: Das Antwortformat der Zernio-Statistik ist noch ungeprueft -> beim ersten echten Lauf kontrollieren.
"""
import json, pathlib, statistics, datetime
import post

ROOT = pathlib.Path(__file__).parent
posted = json.loads((ROOT / "posted.json").read_text(encoding="utf-8")) if (ROOT / "posted.json").exists() else {}
daten = {}
for ordner, info in posted.items():
    pid = (info.get("antwort") or {}).get("_id") or (info.get("antwort") or {}).get("id")
    if not pid:
        continue
    st, d = post.api("GET", f"/posts/{pid}")
    if st != 200:
        continue
    views = None
    for k in ("views", "viewCount", "plays"):
        for quelle in (d, d.get("analytics") or {}, (d.get("post") or {}).get("analytics") or {}):
            if isinstance(quelle, dict) and isinstance(quelle.get(k), (int, float)):
                views = quelle[k]
    if views is None:
        continue
    o = pathlib.Path(ordner)
    titel = json.loads((o / "script.json").read_text(encoding="utf-8")).get("titel", o.name)
    nische = o.parent.name
    daten.setdefault(nische, []).append((views, titel + " | hook: " +
                                         json.loads((o / "script.json").read_text(encoding="utf-8"))["zeilen"][0]))

gewinner = {}
for nische, liste in daten.items():
    liste.sort(reverse=True)
    gewinner[nische] = {"top": [t for _, t in liste[:5]], "flop": [t for _, t in liste[-5:]] if len(liste) >= 10 else [],
                        "median_views": statistics.median(v for v, _ in liste), "anzahl": len(liste)}
(ROOT / "gewinner.json").write_text(json.dumps(gewinner, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({n: {"median": g["median_views"], "anzahl": g["anzahl"]} for n, g in gewinner.items()}, ensure_ascii=False))


# --- FreeLLMAPI schreibt seine eigenen Regeln neu (regeln/<nische>.md), gilt ab dem naechsten Video ---
import auto, gehirn
(ROOT / "regeln").mkdir(exist_ok=True)
for nische, liste in daten.items():
    if len(liste) < 4:
        continue
    alt = gehirn.regeln(nische)
    zeilen = "\n".join(f"{int(v)} views | {t}" for v, t in liste)
    prompt = ("You run this TikTok channel alone. Below are your videos with their real view counts (title | first line). "
              "Compare the best and the worst: what do the winners do differently (hook type, topic, wording, length)? "
              "Rewrite your rule list: max 10 short, concrete, testable rules for the next videos. Keep rules that the data "
              "supports, drop rules it contradicts, never invent numbers.\n\n"
              f"Current rules:\n{alt or '(none yet)'}\n\nData:\n{zeilen}\n\nReturn ONLY the rules as a markdown bullet list.")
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
