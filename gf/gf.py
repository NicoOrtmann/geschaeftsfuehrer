"""Der Geschaeftsfuehrer (FreeLLM). Laeuft in GitHub Actions, liest Ziele/Regeln aus dem Vault,
plant den Tag, laesst die Abteilungen produzieren, postet, schreibt Berichte zurueck in den Vault.

  python gf/gf.py plan                 Tagesplan (morgens)
  python gf/gf.py produziere <nische>  ein Video bauen, pruefen, posten
  python gf/gf.py bericht              Tagesbericht in den Vault
  python gf/gf.py lernen               echte Zahlen -> Lagebild + eigene Regeln (taeglich abends, Zahlen zusaetzlich vor jedem Video)
"""
import datetime, json, os, pathlib, sys, traceback

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))
import auto, gehirn, post  # noqa: E402

VAULT = pathlib.Path(os.environ.get("VAULT_DIR", ROOT.parent / "vault"))
GF_VAULT = VAULT / "02 Projekte" / "00 Aktiv" / "Geschaeftsfuehrer"
PLAN = ROOT / "plan.json"
LOG = ROOT / "log"
HEUTE = f"{datetime.date.today()}"
CHEF = "gpt-oss-120b"


def log(ereignis, **daten):
    LOG.mkdir(exist_ok=True)
    with open(LOG / f"{HEUTE}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"zeit": datetime.datetime.now().strftime("%H:%M"), "ereignis": ereignis, **daten},
                           ensure_ascii=False) + "\n")


def vault_text(name, standard=""):
    f = GF_VAULT / name
    return f.read_text(encoding="utf-8") if f.exists() else standard


def ziele():
    return vault_text("ZIELE.md", (ROOT / "ZIELE.md").read_text(encoding="utf-8") if (ROOT / "ZIELE.md").exists() else "")


def statistik_kurz():
    """Echte Zahlen aus lernen.py (zahlen.json): je Video Views, Likes, Halte-Quote nach 3 s."""
    f = ROOT / "zahlen.json"
    if not f.exists():
        return "(noch keine Zahlen)"
    z = json.loads(f.read_text(encoding="utf-8"))
    zeilen = [f"{v['datum']} {v['konto']} views={v['views']} likes={v['likes']} "
              f"gehalten_3s={round((v['halt_3s'] or 0) * 100)}% sehdauer={v['sehdauer_s']}s/{v['dauer_s']}s | {v['titel'][:60]}"
              for v in z.get("videos", [])[:30]]
    lagen = [f"[{n}] {gehirn.zahlen(n)}" for n in json.loads((ROOT / "gewinner.json").read_text(encoding="utf-8"))] \
        if (ROOT / "gewinner.json").exists() else []
    return f"Stand {z.get('stand')}\n" + "\n".join(lagen + zeilen)


# ------------------------------------------------------------------ Planen
def plan():
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    abteilungen = sorted({n for k in konten.values() if k.get("aktiv") for n in k["nischen"]})
    prompt = (f"You are the managing director (Geschaeftsfuehrer) of a small faceless-video company. Today is {HEUTE}.\n"
              f"OWNER'S GOALS:\n{ziele()}\n\nDEPARTMENTS (each runs a TikTok channel): {abteilungen}\n"
              f"LEARNED RULES:\n" + "\n".join(f"[{n}]\n{gehirn.regeln(n)}" for n in abteilungen) +
              f"\n\nRECENT POSTS AND VIEWS:\n{statistik_kurz()}\n\nYESTERDAY'S REPORT:\n{vault_text('letzter_bericht.md')[:2500]}\n\n"
              "Make today's plan. For every department: how many videos (1-3), ONE concrete experiment to test today "
              "(change only one variable: hook type, topic family, length, pacing or visual style) and a topic direction. "
              'Return ONLY JSON: {"abteilungen": {"<name>": {"videos": n, "experiment": "...", "themen": "..."}}, '
              '"fokus_des_tages": "...", "risiken": "..."}')
    p = gehirn._json(auto.llm(prompt, model=CHEF), key="abteilungen")
    p["datum"] = HEUTE
    PLAN.write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
    log("plan", plan=p)
    print(json.dumps(p, indent=1, ensure_ascii=False))


# ------------------------------------------------------------------ Produzieren
def produziere(nische):
    import team
    try:                      # Zahlen vor jedem Video frisch holen -> alle Rollen sehen den aktuellen Stand (Nico 08.12.)
        import lernen
        lernen.main()
    except Exception as e:
        print(f"Zahlen nicht aktualisiert: {str(e)[:150]}")
    p = json.loads(PLAN.read_text(encoding="utf-8")) if PLAN.exists() else {}
    auftrag = (p.get("abteilungen") or {}).get(nische, {})
    auto.NICHEN[nische]["experiment"] = auftrag.get("experiment", "")
    auto.NICHEN[nische]["themen_hinweis"] = auftrag.get("themen", "")
    state = json.loads(auto.STATE.read_text(encoding="utf-8")) if auto.STATE.exists() else {}
    bisher = state.setdefault(nische, [])
    # Wächter 11.12.: ein zweiter Versuch, statt den Slot bei LLM-Aussetzern/ungueltigem Skript zu verlieren
    for versuch in range(2):
        try:
            result = team.bauen(nische, bisher)
            if len(result) == 3:
                titel, q, sperrt = result
            else:
                titel, q = result
                sperrt = False
            break
        except Exception as e:
            log("fehler", nische=nische, fehler=str(e)[:500], versuch=versuch + 1)
            traceback.print_exc()
            if versuch == 1:
                raise SystemExit(1)
            print(f"  Bauen fehlgeschlagen ({str(e)[:120]}) -> zweiter Versuch in 60 s")
            import time
            time.sleep(60)
    bisher.append(titel)
    if getattr(team, 'QUELL_TITEL', None):
        state.setdefault(f'{nische}_quellen', []).append(team.QUELL_TITEL)
    auto.STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
    ordner = max((auto.OUT / nische).glob("*/script.json"), key=lambda f: f.stat().st_mtime).parent
    d = json.loads((ordner / "script.json").read_text(encoding="utf-8"))
    eintrag = {"nische": nische, "titel": titel, "qc": q.get("ok"), "note": d.get("video_note"),
               "stimme": d.get("stimme"), "experiment": auftrag.get("experiment"), "ordner": ordner.name, "sperrt": sperrt}
    if q.get("ok") and not sperrt and not (ordner / "SPERREN").exists():
        eintrag["post"] = poste(nische, ordner)
    else:
        eintrag["post"] = "gesperrt (QC/Note)" if not sperrt else f"gesperrt (Note {d.get('video_note')})"
    log("video", **eintrag)
    print(json.dumps(eintrag, ensure_ascii=False))
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            f.write(f"ordner={ordner}\n")


def poste(nische, ordner):
    if os.environ.get("GF_POSTEN", "1") != "1":
        return "Posten aus (GF_POSTEN=0)"
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    name, konto = next(((n, k) for n, k in konten.items() if nische in k["nischen"] and k.get("aktiv")), (None, None))
    if not konto:
        return "kein aktives Konto"
    posted = json.loads(post.POSTED.read_text(encoding="utf-8")) if post.POSTED.exists() else {}
    if sum(1 for v in posted.values() if v["konto"] == name and v["zeit"].startswith(HEUTE)) >= konto.get("max_pro_tag", 3):
        return "Tageslimit erreicht"
    # Duplikat-Check: Quelle, Titel, Thema prüfen
    s = json.loads((ordner / "script.json").read_text(encoding="utf-8")) if (ordner / "script.json").exists() else {}
    thema_neu = s.get("thema", "").lower()
    titel_neu = s.get("titel", "").lower()
    quelle_neu = s.get("quelle", "").lower()
    for v in posted.values():
        if v["konto"] == name:
            if thema_neu and thema_neu == str(v.get("thema", "")).lower():
                return f"Duplikat-Thema: {thema_neu[:80]}"
            if titel_neu and titel_neu == str(v.get("titel", "")).lower():
                return f"Duplikat-Titel: {titel_neu[:80]}"
            if quelle_neu and quelle_neu == str(v.get("quelle", "")).lower():
                return f"Duplikat-Quelle: {quelle_neu[:80]}"
    caption = " ".join((ordner / "caption.txt").read_text(encoding="utf-8").split())
    url = post.hochladen(ordner / "video.mp4")
    st, d = post.api("POST", "/posts", {
        "content": caption, "mediaItems": [{"type": "video", "url": url}],
        "platforms": [{"platform": "tiktok", "accountId": konto["accountId"]}],
        "tiktokSettings": {"privacy_level": konto.get("privacy", "PUBLIC_TO_EVERYONE"), "allow_comment": True,
                           "allow_duet": True, "allow_stitch": True, "content_preview_confirmed": True,
                           "express_consent_given": True, "is_aigc": True},
        "publishNow": True})
    if st not in (200, 201, 202):
        return f"Fehler {st}: {str(d)[:200]}"
    # Duplikat-Kennzeichen VOR dem Upload committen
    posted[str(ordner.relative_to(ROOT))] = {"konto": name, "zeit": datetime.datetime.now().isoformat(timespec="minutes"),
                                             "titel": s.get("titel"), "hook": (s.get("zeilen") or [""])[0], "stil": s.get("stil"),
                                             "thema": s.get("thema", ""), "quelle": s.get("quelle", ""),
                                             "antwort": {k: v for k, v in {**d, **(d.get("post") or {})}.items()
                                                         if k in ("_id", "id", "status")}}
    post.POSTED.write_text(json.dumps(posted, indent=1, ensure_ascii=False), encoding="utf-8")
    return f"gepostet ({name})"


# ------------------------------------------------------------------ Bericht
def ueberwachung():
    """S1: Notenverteilung + Anteil ausgelassener Slots; ntfy-Push bei Kritiker-Inflation."""
    import statistics
    zeilen = []
    if (LOG / f"{HEUTE}.jsonl").exists():
        for z in (LOG / f"{HEUTE}.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                zeilen.append(json.loads(z))
            except ValueError:
                pass
    videos = [z for z in zeilen if z.get("ereignis") == "video"]
    noten = [v.get("note") for v in videos if isinstance(v.get("note"), (int, float))]
    ausgelassen = sum(1 for v in videos if str(v.get("post", "")).startswith("gesperrt"))
    fehler = sum(1 for z in zeilen if z.get("ereignis") == "fehler")
    anteil = ausgelassen / len(videos) if videos else 0
    zeile = (f"S1-Ueberwachung: {len(videos)} Slots, {len(noten)} Noten, Ausgelassen {ausgelassen}/{len(videos)} "
             f"({round(anteil * 100)}%), Fehler {fehler}."
             + (f" Noten: {sorted(noten)} (Median {statistics.median(noten)})." if noten else " Keine Noten."))
    log("ueberwachung", text=zeile, anteil_ausgelassen=round(anteil, 2), noten=noten)
    print(zeile)
    # Noten-Median ueber 2 Tage: Kritiker-Inflation -> Push
    med_heute = statistics.median(noten) if noten else None
    med_gestern = None
    gestern = f"{datetime.date.today() - datetime.timedelta(days=1)}"
    if (LOG / f"{gestern}.jsonl").exists():
        n2 = []
        for z in (LOG / f"{gestern}.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(z)
                if e.get("ereignis") == "video" and isinstance(e.get("note"), (int, float)):
                    n2.append(e["note"])
            except ValueError:
                pass
        med_gestern = statistics.median(n2) if n2 else None
    topic = os.environ.get("NTFY_TOPIC")
    if topic:
        if videos and anteil > 0.5:
            try:
                import urllib.request
                req = urllib.request.Request(f"https://ntfy.sh/{topic}", zeile.encode(),
                                             {"Title": "S1: >50% Slots ausgelassen", "Tags": "rotating_light"})
                urllib.request.urlopen(req, timeout=15)
            except Exception as e:
                print(f"  ntfy-Push fehlgeschlagen: {e}")
        elif med_heute is not None and med_gestern is not None and med_heute - med_gestern > 1:
            try:
                import urllib.request
                msg = f"Kritiker-Inflation: Median {med_gestern} -> {med_heute}"
                req = urllib.request.Request(f"https://ntfy.sh/{topic}", msg.encode(),
                                             {"Title": "S1: Noten-Median gestiegen", "Tags": "warning"})
                urllib.request.urlopen(req, timeout=15)
            except Exception as e:
                print(f"  ntfy-Push fehlgeschlagen: {e}")
    return zeile


def bericht():
    ueber = ueberwachung()
    ereignisse = (LOG / f"{HEUTE}.jsonl").read_text(encoding="utf-8") if (LOG / f"{HEUTE}.jsonl").exists() else ""
    prompt = (f"You are the managing director. Write today's short report ({HEUTE}) for the owner, IN GERMAN, informal 'du', "
              "max 15 lines, result first: what was produced and posted, critic scores, failures and their cause, "
              "what the experiments showed, ONE decision for tomorrow, and anything the owner must do (keys, quotas). "
              f"No invented numbers.\n\nGOALS:\n{ziele()[:1500]}\n\nTODAY'S LOG:\n{ereignisse[:6000]}\n\n"
              f"{ueber}\n\nRECENT POSTS AND VIEWS:\n{statistik_kurz()}\n\nReturn plain markdown.")
    text = auto.llm(prompt, model=CHEF).strip()
    GF_VAULT.mkdir(parents=True, exist_ok=True)
    (GF_VAULT / "Berichte").mkdir(exist_ok=True)
    kopf = f"---\nname: gf-bericht-{HEUTE}\ndescription: Tagesbericht des FreeLLM-Geschaeftsfuehrers vom {HEUTE}\n---\n"
    (GF_VAULT / "Berichte" / f"{HEUTE}.md").write_text(kopf + text + "\n", encoding="utf-8")
    (GF_VAULT / "letzter_bericht.md").write_text(text + "\n", encoding="utf-8")
    print(text)


def lernen():
    import runpy
    runpy.run_path(str(ROOT / "lernen.py"), run_name="__main__")
    log("lernen")


if __name__ == "__main__":
    a = sys.argv[1:] or ["plan"]
    {"plan": plan, "bericht": bericht, "lernen": lernen}.get(a[0], lambda: produziere(a[1]))()
