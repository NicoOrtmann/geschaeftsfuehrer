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


def zahlen(nische, vorbilder=True):
    """Lagebild aus lernen.py (echte Views, Halte-Quoten, Likes) + beste/schwaechste Hooks (nur mit vorbilder=True)."""
    f = ROOT / "gewinner.json"
    if not f.exists():
        return ""
    try:
        g = json.loads(f.read_text(encoding="utf-8")).get(nische) or {}
    except ValueError:
        return ""
    t = g.get("lage") or ""
    if vorbilder and g.get("top"):
        t += "\nBest videos so far (learn from their opening): " + " || ".join(g["top"])
    if vorbilder and g.get("flop"):
        t += "\nWeakest videos (avoid their opening): " + " || ".join(g["flop"])
    return t.strip()


VORBILD_ROLLEN = {"Themen-Kritiker", "Autor", "Ideen-Chef", "Themenplanung"}   # S2: nur diese sehen Top/Flop-Hooks


def system_prompt(nische, cfg, vorbilder=False):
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
    z = zahlen(nische, vorbilder)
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


def artikel_format(thema):
    """'Artikeltitel: Hook' - vor dem Doppelpunkt ein kurzer Name (1-8 Woerter), kein anonymer Satz ('A man ...')."""
    name, sep, hook = str(thema).partition(":")
    name = name.strip()
    woerter = name.split()
    return bool(sep and hook.strip() and 1 <= len(woerter) <= 8
                and not re.match(r"(a|an|one|someone|nobody|the strangest|the most)\b", name, re.I))


_SCHULE, _GEWALT = r"\b(school|kindergarten|college|university|campus)\b", r"\b(shooting|massacre|murders?|stabbing|killings?)\b"
SCHULGEWALT = re.compile(f"{_SCHULE}.*{_GEWALT}|{_GEWALT}.*{_SCHULE}", re.I)


def schulgewalt(thema):
    """Übergabe 22.12.: Gewalttaten an Schulen vor der Themenwahl ausschließen. Geprüft wird nur der Artikelname."""
    return bool(SCHULGEWALT.search(str(thema).split(":", 1)[0]))


def naechstes_thema(nische, cfg, llm):
    """FreeLLMAPI fuehrt einen Themen-Backlog und fuellt ihn selbst auf."""
    t = json.loads(THEMEN.read_text(encoding="utf-8")) if THEMEN.exists() else {}
    b = t.setdefault(nische, {"offen": [], "erledigt": []})
    beleg = cfg.get("quelle") == "wikipedia"   # Nico 13.12.: Echoes nur dokumentierte Ereignisse mit eigenem Artikel
    if beleg:   # alte Einzeiler ohne Artikelnamen fanden nie eine Quelle (Trockenlauf 12./13.12.: 7 von 9) -> ueberspringen
        weg = [x for x in b["offen"] if not artikel_format(x) or schulgewalt(x)]
        if weg:
            b["offen"] = [x for x in b["offen"] if x not in weg]
            b["erledigt"] += [x for x in weg if x not in b["erledigt"]]
            print(f"  Themen-Backlog: {len(weg)} Themen ohne Artikelnamen oder mit Schulgewalt uebersprungen")
    if len(b["offen"]) < 3:
        prompt = (f"Channel brief: {cfg['auftrag']}\n\nPlan 15 NEW video topics for this channel. Each topic one short line, "
                  "concrete (a specific event/trick/case, not a category), varied, likely to stop the scroll. "
                  + ("Every topic MUST be a real, well-documented event that has its OWN English Wikipedia article. Write each "
                     "topic as '<exact English Wikipedia article title>: <one-line hook>'. The title before the colon is only "
                     "used for research, the rules below apply to the hook after it. No invented, unverifiable or anonymous "
                     "cases ('a man', 'a family', 'a worker'). " if beleg else "")
                  # 28.12.: 9 von 56 Terminen fielen erst nach der Recherche am Bildbestand aus
                  + ("The video may only show real, freely licensed images of the event itself. Prefer events with many "
                     "historical photographs, drawings or documents on Wikimedia Commons; avoid modern cases without public images. No attacks at schools. "
                     if beleg and cfg.get("ki_bilder") is False else "")
                  + (f"Already done, do not repeat: {b['erledigt'][-60:]}\n" if b["erledigt"] else "")
                  + (f"Learned rules to respect:\n{regeln(nische)}\n" if regeln(nische) else "")
                  + 'Return ONLY a JSON array of strings.')
        try:
            neu = [str(x).strip() for x in _json(llm(prompt, system=system_prompt(nische, cfg, vorbilder=True))) if str(x).strip()]
            gut = [x for x in neu if artikel_format(x) and not schulgewalt(x)] if beleg else neu
            b["offen"] += [x for x in gut if x not in b["erledigt"] and x not in b["offen"]]
            print(f"  Themenplanung: +{len(gut)} Themen" + (f" ({len(neu) - len(gut)} ohne Artikelnamen verworfen)" if len(gut) < len(neu) else ""))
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
