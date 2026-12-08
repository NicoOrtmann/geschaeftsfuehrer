"""Das 'Gehirn' von FreeLLMAPI: Vault-Skills als Arbeitsanweisung, eigene Themenplanung,
Faktencheck mit zweitem Modell, selbst geschriebene Regeln (regeln/<nische>.md, von lernen.py gepflegt).
Skills werden bei JEDEM Lauf frisch aus dem Master gelesen -> Aenderungen im Vault wirken sofort.
"""
import json, re, pathlib

ROOT = pathlib.Path(__file__).parent
import os
SKILLS = pathlib.Path(os.environ.get("SKILLS_DIR", r"C:\Skills-Sammlung\master"))
STANDARD_SKILLS = ["hook-schreiben", "kurzvideo-skript"]
THEMEN = ROOT / "themen.json"
REGELN = ROOT / "regeln"


def skill_text(name, cap=3500):
    f = SKILLS / name / "SKILL.md"
    if not f.exists():
        return ""
    t = f.read_text(encoding="utf-8")
    t = re.sub(r"^---.*?---\s*", "", t, flags=re.S)          # Frontmatter weg
    t = re.split(r"\n## (Quellen|Grenzen)", t)[0]              # Quellen/Grenzen weg (betreffen nicht den Worker)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return f"### SKILL: {name}\n{t[:cap]}"


def regeln(nische):
    f = REGELN / f"{nische}.md"
    return f.read_text(encoding="utf-8").strip() if f.exists() else ""


def zahlen(nische):
    """Lagebild aus lernen.py (echte Views, Halte-Quoten, Likes) + beste/schwaechste Hooks."""
    f = ROOT / "gewinner.json"
    if not f.exists():
        return ""
    try:
        g = json.loads(f.read_text(encoding="utf-8")).get(nische) or {}
    except ValueError:
        return ""
    t = g.get("lage") or ""
    if g.get("top"):
        t += "\nBest videos so far (learn from their opening): " + " || ".join(g["top"])
    if g.get("flop"):
        t += "\nWeakest videos (avoid their opening): " + " || ".join(g["flop"])
    return t.strip()


def system_prompt(nische, cfg):
    skills = [skill_text(s) for s in cfg.get("skills", STANDARD_SKILLS)]
    teile = [f"You are the autonomous content worker for the TikTok channel '{cfg['kanal']}'. "
             "You plan, write and check short videos alone, nobody edits after you. "
             "The owner's house rules from his knowledge base follow (written in German; apply them). "
             + ("LANGUAGE: everything viewers hear or read (voiceover, on-screen words, prompts, hooks, stickers, captions) is natural, "
                "casual GERMAN, informal 'du', like a young German creator; JSON keys stay as given. "
                if cfg.get("sprache") == "de" else "Write all output in English. ") +
             "Rules about Nico posting himself, Try AI specifics or tools you do not have can be ignored; "
             "everything about hooks, structure, honesty and quality is binding.\n"]
    teile += [s for s in skills if s]
    v = REGELN.parent / "vorbilder" / f"{nische}.md"
    if v.exists():
        teile.append("### WHAT WORKS FOR SUCCESSFUL CHANNELS IN THIS NICHE (studied breakout videos)\n" + v.read_text(encoding="utf-8").strip()[:1500])
    z = zahlen(nische)
    if z:
        teile.append("### YOUR CHANNEL'S REAL TIKTOK NUMBERS (updated daily, they decide what works)\n" + z)
    r = regeln(nische)
    if r:
        teile.append("### YOUR OWN LEARNED RULES (from real view data, highest priority)\n" + r)
    return "\n\n".join(teile)


def _json(txt, key=None):
    """Robust: Denk-Bloecke weg, dann jeden JSON-Kandidaten probieren (letzter passender gewinnt)."""
    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S)
    dec, treffer = json.JSONDecoder(strict=False), []
    for m in re.finditer(r"[\[{]", txt):
        try:
            obj, _ = dec.raw_decode(txt[m.start():])
        except ValueError:
            continue
        if key is None or (isinstance(obj, dict) and key in obj):
            treffer.append(obj)
    if not treffer and key is not None:
        # Fallback: groesstes JSON-Objekt nehmen, falls das Modell den Schluessel anders benannt hat
        return _json(txt, None)
    if not treffer:
        raise ValueError("kein JSON in der Antwort")
    return max(treffer, key=lambda o: len(json.dumps(o))) if key is None else treffer[-1]


def naechstes_thema(nische, cfg, llm):
    """FreeLLMAPI fuehrt einen Themen-Backlog und fuellt ihn selbst auf."""
    t = json.loads(THEMEN.read_text(encoding="utf-8")) if THEMEN.exists() else {}
    b = t.setdefault(nische, {"offen": [], "erledigt": []})
    if len(b["offen"]) < 3:
        prompt = (f"Channel brief: {cfg['auftrag']}\n\nPlan 15 NEW video topics for this channel. Each topic one short line, "
                  "concrete (a specific event/trick/case, not a category), varied, likely to stop the scroll. "
                  + (f"Already done, do not repeat: {b['erledigt'][-60:]}\n" if b["erledigt"] else "")
                  + (f"Learned rules to respect:\n{regeln(nische)}\n" if regeln(nische) else "")
                  + 'Return ONLY a JSON array of strings.')
        try:
            neu = [str(x).strip() for x in _json(llm(prompt, system=system_prompt(nische, cfg))) if str(x).strip()]
            b["offen"] += [x for x in neu if x not in b["erledigt"] and x not in b["offen"]]
            print(f"  Themenplanung: +{len(neu)} Themen")
        except Exception as e:
            print(f"  Themenplanung fehlgeschlagen: {e}")
    thema = b["offen"].pop(0) if b["offen"] else None
    if thema:
        b["erledigt"].append(thema)
    THEMEN.write_text(json.dumps(t, indent=1, ensure_ascii=False), encoding="utf-8")
    return thema


def faktencheck(d, cfg, llm):
    """Zweites, staerkeres Modell prueft. Bei Zweifel -> verwerfen (lieber kein Video als ein falsches)."""
    prompt = ("You are a strict fact-checker. Check every factual claim in this TikTok script (names, dates, numbers, "
              "places, how things work). Legends/theories are fine only if clearly labelled as such. "
              f"Channel brief: {cfg['auftrag']}\n\nScript:\n" + "\n".join(d["zeilen"]) +
              '\n\nReturn ONLY JSON: {"ok": true/false, "probleme": ["..."]}. ok=false if ANY claim is wrong or doubtful.')
    try:
        r = _json(llm(prompt, model="auto:smart"), key="ok")
        return bool(r.get("ok")), r.get("probleme", [])
    except Exception as e:
        return (not cfg.get("fakten_pflicht", True)), [f"Faktencheck nicht moeglich: {e}"]
