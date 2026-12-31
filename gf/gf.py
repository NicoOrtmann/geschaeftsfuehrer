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
import auto, gehirn, noten, post, termine, wochenbrief  # noqa: E402

VAULT = pathlib.Path(os.environ.get("VAULT_DIR", ROOT.parent / "vault"))
GF_VAULT = VAULT / "02 Projekte" / "00 Aktiv" / "Geschaeftsfuehrer"
PLAN = ROOT / "plan.json"
LOG = ROOT / "log"
HEUTE = f"{datetime.date.today()}"
CHEF = "gpt-oss-120b"
CI = os.environ.get("GITHUB_ACTIONS") == "true"   # oeffentliches Repo: in Actions-Logs keine Noten, Zahlen, Kritik-Texte


def log(ereignis, **daten):
    LOG.mkdir(exist_ok=True)
    tag = daten["geplant"][:10] if daten.get("termin_id") else HEUTE
    with open(LOG / f"{tag}.jsonl", "a", encoding="utf-8") as f:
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
def laufdaten(nische, nr):
    import uuid
    lauf = os.environ.get("GITHUB_RUN_ID") or f"lokal-{uuid.uuid4()}"
    return termine.dispatch(nische, os.environ.get("GF_GEPLANT"),
                            f"{lauf}/{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}/{nische}", nr)


def timeoutdaten(nische):
    daten = laufdaten(nische, 1)
    tag = daten["geplant"][:10] if daten["termin_id"] else HEUTE
    daten["versuch"] += max((z["versuch"] for z in _tag(tag)
                            if z.get("lauf_id") == daten["lauf_id"] and isinstance(z.get("versuch"), int)), default=0)
    return daten


def produziere(nische):
    daten = laufdaten(nische, 1)
    try:
        _produziere(nische, daten)
    except Exception as e:
        log("fehler", nische=nische, fehler=f"unerwartet: {str(e)[:300]}", **daten)
        traceback.print_exc()
        raise SystemExit(1)


def _bauziel(nische, titel, q, versand):
    """Der QC-Befund gilt für genau einen Bau, unabhängig von Datei-Zeitstempeln."""
    basis = (auto.OUT / nische).resolve()
    if "ordner" in q:
        ziele = [pathlib.Path(q["ordner"]).resolve()]
    else:
        # Ältere Adapter ohne QC-Pfad. Keine ungeprüfte Auswahl bei Gleichstand.
        ziele = [p.parent.resolve() for p in basis.glob("*/script.json")]
    passend = []
    for ziel in ziele:
        datei = ziel / "script.json"
        if ziel.parent != basis or datei.is_symlink() or not datei.is_file():
            continue
        d = json.loads(datei.read_text(encoding="utf-8"))
        if d.get("titel") == titel or (not versand and len(ziele) == 1 and not d.get("titel")):
            passend.append((ziel, d))
    if len(passend) != 1:
        raise RuntimeError("QC-Ziel fehlt, ist mehrdeutig oder passt nicht zum Titel")
    return passend[0]


def _marker():
    return json.loads(post.POSTED.read_text(encoding="utf-8")) if post.POSTED.exists() else {}


def _termin_belegt(tid, posted):
    return bool(tid) and any(v.get("termin_id") == tid for v in posted.values())


def _produziere(nische, daten):
    import team
    if CI and os.environ.get("GF_POSTEN") == "1" and termine.tagesplan(HEUTE).get(daten.get("termin_id")) is True:
        log("video", **daten, nische=nische, post="ausgelassen (Reserve ohne Freigabe)", sperrt=True)
        return
    tid = daten.get("termin_id")
    versand = os.environ.get("GF_POSTEN", "1") == "1"
    if versand and tid and (_termin_belegt(tid, _marker()) or any(
            isinstance(z, dict) and z.get("termin_id") == tid and z.get("ereignis") == "video"
            and str(z.get("post", "")).startswith("gepostet") for z in _tag(tid[:10]))):
        # Keine weitere Videozeile, die den vorigen Ausgang überschreiben würde.
        log("duplikat", **daten, nische=nische, grund="Termin gemeldet oder Ausgang offen, kein Neubau")
        return
    if pausiert(nische):
        log("video", **daten, nische=nische, post="ausgelassen (Kanal pausiert, nicht gebaut)", sperrt=True)
        print(f"{nische}: Kanal pausiert -> nicht gebaut")
        return
    if auto.NICHEN.get(nische, {}).get("themenkarten"):
        karten_warnen()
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
    import kritiker_check
    if os.environ.get("GF_POSTEN", "1") == "1" and tageslimit_erreicht(nische):
        log("video", **daten, nische=nische, post="ausgelassen (Tageslimit erreicht, nicht gebaut)", sperrt=True)
        print(f"{nische}: Tageslimit erreicht -> nicht gebaut")
        return
    # Wächter 11.12.: ein zweiter Versuch, statt den Slot bei LLM-Aussetzern/ungueltigem Skript zu verlieren
    for versuch in range(2):
        daten["versuch"] = versuch + 1
        info = wochenbrief.lesen(VAULT, HEUTE, nische)
        auto.NICHEN[nische]["_muse"] = info
        if info:
            daten["muse"] = info
        else:
            daten.pop("muse", None)
        try:
            titel, q, sperrt = team.bauen(nische, bisher)
            break
        except kritiker_check.HarteSperre as e:   # Nico 12.12.: nach den Umbau-Runden weiter verletzt -> Slot auslassen, im Bericht melden (kein 2. Versuch)
            log("video", **daten, nische=nische, post=f"ausgelassen (harte Sperre: {str(e)[:200]})", sperrt=True)
            print(f"{nische}: Slot ausgelassen (harte Sperre)" if CI else f"Slot ausgelassen: harte Sperre: {e}")
            return
        except Exception as e:
            log("fehler", nische=nische, fehler=str(e)[:500], **daten)
            traceback.print_exc()
            if versuch == 1:
                raise SystemExit(1)
            print(f"  Bauen fehlgeschlagen ({str(e)[:120]}) -> zweiter Versuch in 60 s")
            import time
            time.sleep(60)
    ordner, d = _bauziel(nische, titel, q, versand and q.get("ok") and not sperrt)
    bisher.append(titel)
    if getattr(team, 'QUELL_TITEL', None):
        state.setdefault(f'{nische}_quellen', []).append(team.QUELL_TITEL)
    auto.STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
    if info.get("vorgabe") and d.get("zeilen"):
        import serie
        info["treffer"] = serie.mechanismus(d["zeilen"][0]) == info["vorgabe"]
    eintrag = {"nische": nische, "titel": titel, "qc": q.get("ok"), "note": d.get("video_note"),
               "noten_runden": [r.get("note") for r in d.get("noten_runden") or []],
               "umbau_sek": (d.get("noten_runden") or [{}])[-1].get("sek"),
               **({} if CI else {"skript_note": d.get("skript_note"), "el_zeichen": d.get("el_zeichen")}),   # Review 12.12.: Kontodetails nicht ins oeffentliche Repo-Log
               "ausweichstimme": d.get("ausweichstimme"),
               "note_unter_mindest": (ordner / "NOTE_UNTER_MINDEST").exists(),
               "skript_note_unter_mindest": "skript_note" in d and not noten.genuegt(d["skript_note"], auto.NICHEN[nische]),
               "stimme": d.get("stimme"), "experiment_geplant": auftrag.get("experiment"), "ordner": ordner.name, "sperrt": sperrt}
    if sperrt or (ordner / "SPERREN").exists():
        grund = (ordner / "SPERREN").read_text(encoding="utf-8").strip() if (ordner / "SPERREN").exists() else ""
        eintrag["post"] = (f"gesperrt ({grund[:300]})" if grund.startswith("harte Sperre")
                           else f"gesperrt (Note {d.get('video_note')} < {auto.NICHEN[nische].get('mindestnote', 8)})")
    elif not q.get("ok"):
        eintrag["post"] = f"gesperrt (QC: {str(q.get('fehler'))[:120]})"
    else:
        try:
            eintrag["post"] = poste(nische, ordner)
        except Exception as e:   # S1: auch Upload-/Push-Fehler landen im Tagesbericht und geben Exit != 0
            log("fehler", nische=nische, fehler=f"Posten: {str(e)[:400]}", ordner=ordner.name, **daten)
            traceback.print_exc()
            raise SystemExit(1)
    if "gesperrt" in str(eintrag.get("post", "")).lower():   # Codex 13.12.: Sperre am letzten Tor auch im Feld 'sperrt'
        eintrag["sperrt"] = True
    eintrag["archiv"] = _archivieren(ordner, nische, str(eintrag.get("post", "")).startswith("gepostet"))
    log("video", **daten, **eintrag)
    print(json.dumps(eintrag, ensure_ascii=False) if not CI else f"{nische}: {str(eintrag.get('post'))[:40]}")   # oeffentliche Logs
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            f.write(f"ordner={ordner}\n")


def _archivieren(ordner, nische, gepostet):
    """Nico 12.12.: Frame 0 + Raster. Gepostet -> gf/archiv/ (Repo, Kalibrierung). Gesperrt/nicht gepostet -> nur in den
    Videoordner (gitignored; in Actions als Artefakt, 30 Tage), nie ins oeffentliche Repo. Fehler kosten den Slot nicht."""
    try:
        import kritiker_check
        z = kritiker_check.archivieren(ordner, nische, basis=None if gepostet else ordner)
        return ("repo:" if gepostet else "lokal:") + z.name
    except Exception as e:
        print(f"  Archiv nicht geschrieben: {str(e)[:150]}")
        return None


def pausiert(nische):
    """Die Abteilung hat ein Konto, aber kein aktives (konten.json) -> nichts bauen, keine Stimm-Zeichen verbrauchen."""
    datei = ROOT / "konten.json"
    konten = json.loads(datei.read_text(encoding="utf-8")) if datei.exists() else {}
    eigene = [k for k in konten.values() if nische in k["nischen"]]
    return bool(eigene) and not any(k.get("aktiv") for k in eigene)


AUSFALL_H = 24


def ausfall_pruefen():
    """31.12.: Alarm, wenn seit AUSFALL_H kein Post belegt ist (Annahme durch Zernio). Nur bei eingeschaltetem Posten und
    einmal je Ausfall: gemerkt wird der letzte belegte Post, nach dem gemeldet wurde."""
    if os.environ.get("GF_POSTEN", "1") != "1":
        return
    letzter = max((str(v.get("zeit", "")) for v in _marker().values() if v.get("status_s1") == "gepostet"), default="")
    if letzter and datetime.datetime.now() - datetime.datetime.fromisoformat(letzter) <= datetime.timedelta(hours=AUSFALL_H):
        return
    datei = ROOT / "ausfall_alarm.json"   # gf/*.json sichert der Workflow mit dem Zustand
    if datei.exists() and json.loads(datei.read_text(encoding="utf-8")).get("nach") == letzter:
        return
    if _push(f"Seit {AUSFALL_H} h kein belegter Post", f"Letzter belegter Post: {letzter or 'keiner'}. Logs und Sperren pruefen."):
        datei.write_text(json.dumps({"nach": letzter}), encoding="utf-8")
        log("alarm", grund=f"seit {AUSFALL_H} h kein belegter Post")


def karten_warnen():
    """31.12.: Themenkarten gehen aus -> melden, bevor nichts mehr erscheint. Ein Push je neuem Stand."""
    if os.environ.get("GF_POSTEN", "1") != "1":
        return
    import themenkarten
    frei = len(themenkarten.freie())
    if frei >= themenkarten.WARNUNG_UNTER:
        return
    datei = ROOT / "karten_alarm.json"
    if datei.exists() and json.loads(datei.read_text(encoding="utf-8")).get("frei") == frei:
        return
    print(f"::warning::Themenkarten: nur noch {frei} frei")
    log("alarm", grund=f"nur noch {frei} Themenkarten frei (gf/themenkarten.json)")
    if _push(f"Nur noch {frei} Themenkarten", "Neue Karten in gf/themenkarten.json ergaenzen. Ohne Karten entsteht kein Try-AI-Video."):
        datei.write_text(json.dumps({"frei": frei}), encoding="utf-8")


def _heute_gepostet(posted, konto):
    return sum(1 for v in posted.values() if v["konto"] == konto and v["zeit"].startswith(HEUTE))


def tageslimit_erreicht(nische):
    """Review 12.12.: vor dem Bauen pruefen - sonst baut der ueberzaehlige Slot ein ganzes Video (Stimme, Kritiker) und verwirft es."""
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    name, konto = next(((n, k) for n, k in konten.items() if nische in k["nischen"] and k.get("aktiv")), (None, None))
    if not konto:
        return False
    return _heute_gepostet(_marker(), name) >= konto.get("max_pro_tag", 3)


def serie_felder(s):
    """S2: Gedaechtnis-Felder fuer posted.json / entwuerfe.json aus script.json."""
    import serie
    hook = (s.get("zeilen") or [""])[0]
    stil = s.get("stil") if isinstance(s.get("stil"), dict) else {}
    # Entwurf 13.12.: einmal beim Bau bestimmte Werte (auch None) uebernehmen, nie mit anderen Eingaben neu rechnen -
    # sonst sperrt das letzte Tor ein fertiges Video wegen einer anders geratenen Domaene
    return {"mechanismus": s.get("mechanismus") or serie.mechanismus(hook),
            "familie": s["familie"] if "familie" in s else serie.familie(s.get("thema", "")),
            "domaene": s["domaene"] if "domaene" in s else serie.domaene(s.get("thema", ""), s.get("titel", ""), hook),
            "lizenzen": s.get("lizenzen") or [], "format": stil.get("format"), "look": s.get("look") or stil.get("theme"),
            "cover": s.get("cover"), "cta_wort": s.get("cta_wort"), "musik": s.get("musik"), "stimme": s.get("stimme"),
            **({"karte": s["karte"], "kategorie": s.get("kategorie")} if s.get("karte") else {})}


def serie_sperre(nische, name, ordner, s):
    """S2: harte Gedaechtnis-Sperren am letzten Tor vor dem Upload (auch im Trockenlauf). -> (Grund oder None, frame0_hash)."""
    import kritiker_check, serie
    frueher = serie.gedaechtnis(name)
    hook = (s.get("zeilen") or [""])[0]
    sperre, f0 = kritiker_check.harte_sperren(ordner / "video.mp4", hook, s.get("thema", ""), frueher[-8:])
    if sperre or not s.get("mechanismus"):   # nur S2-gebaute Videos tragen Mechanismus/Domaene/Familie (Altbestand: S1-Tore)
        return sperre, f0
    g = serie.sperren(nische, dict(serie_felder(s), hook=hook, thema=s.get("thema", ""), quelle=s.get("quelle", ""), karte=s.get("karte")), frueher)
    return ("; ".join(g) if g else None), f0


def _annahme(d):
    """Nur eine eindeutige Annahme durch den Dienst, kein öffentlicher Nachweis."""
    if not isinstance(d, dict):
        return None
    eintrag = d.get("post", d)
    if not isinstance(eintrag, dict) or not ("id" in eintrag or "_id" in eintrag):
        return None
    ids = set()
    for teil in (d, eintrag):
        if any(teil.get(k) for k in ("error", "errors", "fehler")) or teil.get("success", True) is not True:
            return None
        # "publishing" ist die reguläre Antwort auf publishNow, so in allen 35 Einträgen von posted.json.
        if str(teil.get("status", "ok")).lower() not in ("ok", "success", "accepted", "publishing", "published", "posted", "sent"):
            return None
        for feld in ("_id", "id"):
            if feld in teil:
                v = teil[feld]
                if not isinstance(v, str) or not v.strip():
                    return None
                ids.add(v)
    if len(ids) == 1:
        return {k: v for k, v in {**d, **eintrag}.items() if k in ("_id", "id", "status")}


def poste(nische, ordner):
    if os.environ.get("GF_POSTEN", "1") != "1":
        return entwurf_merken(nische, ordner)
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    name, konto = next(((n, k) for n, k in konten.items() if nische in k["nischen"] and k.get("aktiv")), (None, None))
    if not konto:
        return "kein aktives Konto"
    tid = laufdaten(nische, 1)["termin_id"]
    posted = _marker()
    if _termin_belegt(tid, posted):
        return "Duplikat-Termin (bereits gemeldet oder Ausgang offen)"
    if _heute_gepostet(posted, name) >= konto.get("max_pro_tag", 3):
        return "Tageslimit erreicht"
    s = json.loads((ordner / "script.json").read_text(encoding="utf-8")) if (ordner / "script.json").exists() else {}
    dup = duplikat(posted, name, ordner, s)
    if dup:
        log("duplikat", nische=nische, grund=dup, ordner=ordner.name)
        return dup
    # S1b: harte Code-Sperren (Nico 12.12.): Frame-0-Hash und Hook/Thema-Aehnlichkeit zu den letzten 8 Posts
    if s.get("karte"):   # zwischen Bau und Upload kann die Karte ablaufen oder geaendert werden
        import themenkarten
        datei = ordner / "caption.txt"
        grund = themenkarten.upload_sperre(s, datei.read_text(encoding="utf-8") if datei.exists() else "")
        if grund:
            log("duplikat", nische=nische, grund=grund, ordner=ordner.name)
            return f"Gesperrt (hart): {grund}"
    import kritiker_check
    sperre, f0 = kritiker_check.harte_sperren(ordner / "video.mp4", (s.get("zeilen") or [""])[0], s.get("thema", ""),
                                              kritiker_check.letzte_posts(name))
    if not sperre:
        sperre, f0 = serie_sperre(nische, name, ordner, s)
    if sperre:
        log("duplikat", nische=nische, grund=sperre, ordner=ordner.name)
        return f"Gesperrt (hart): {sperre}"
    if (ordner / "SPERREN").exists():
        return "gesperrt (bestehende Mediensperre)"
    import tonabnahme
    geplant = os.environ.get("GF_GEPLANT", "")
    regulaer = CI and termine.tagesplan(HEUTE).get(tid) is False
    if regulaer and geplant.startswith(HEUTE):
        video = tonabnahme.automatisch(ordner, nische, auto.NICHEN[nische])
    else:
        video = tonabnahme.geprueft(ordner, nische)
    if video is None:
        return "gesperrt (Stimmprofil oder finale Tonabnahme fehlt oder weicht ab)"
    # S1: Duplikat-Kennzeichen VOR dem Upload schreiben und (in der Cloud) committen -> ein paralleler/spaeterer Lauf sieht es sofort
    schluessel = ordner.relative_to(ROOT).as_posix()
    caption = " ".join((ordner / "caption.txt").read_text(encoding="utf-8").split())
    marker = {"konto": name, "zeit": datetime.datetime.now().isoformat(timespec="minutes"),
              "titel": s.get("titel"), "hook": (s.get("zeilen") or [""])[0], "stil": s.get("stil"),
              "thema": s.get("thema", ""), "quelle": s.get("quelle", ""), "frame0_hash": f0,
              **serie_felder(s), "status_s1": "upload_laeuft", "termin_id": tid}
    _posted_setzen(schluessel, marker)
    try:
        zustand_sichern(f"GF: Duplikat-Kennzeichen {ordner.name}")
        # Nach dem Abgleich kann ein anderer Lauf denselben Termin belegt haben.
        aktuell = _marker()
        if aktuell.pop(schluessel, None) != marker or _termin_belegt(tid, aktuell):
            raise RuntimeError("Termin nach Abgleich nicht eindeutig, kein Upload")
        if _heute_gepostet(aktuell, name) >= konto.get("max_pro_tag", 3):
            _posted_setzen(schluessel, None, erwartet=marker)
            return "Tageslimit erreicht"
        url = post.hochladen(video)
        if not isinstance(url, str) or not url.strip():
            raise RuntimeError("Medienadresse fehlt")
    except Exception:
        _posted_setzen(schluessel, None, erwartet=marker)  # /posts noch nicht aufgerufen
        raise
    body = {
        "content": caption, "mediaItems": [{"type": "video", "url": url}],
        "platforms": [{"platform": "tiktok", "accountId": konto["accountId"]}],
        "tiktokSettings": {"privacy_level": konto.get("privacy", "PUBLIC_TO_EVERYONE"), "allow_comment": True,
                           "allow_duet": True, "allow_stitch": True, "content_preview_confirmed": True,
                           "express_consent_given": True, "is_aigc": True},
        "publishNow": True}
    try:
        st, d = post.api("POST", "/posts", body)
    except Exception:
        st, d = None, None
    # Eindeutige Ablehnung sowie ausdrücklicher Fehler des alten Adapters ohne
    # Termin. Ein Transportfehler nach dem Senden ist keine Ablehnung.
    if st in (400, 401, 403, 404, 405, 413, 415, 422) or (
            not tid and isinstance(st, int) and st >= 400 and isinstance(d, dict) and d.get("error")):
        _posted_setzen(schluessel, None, erwartet=marker)
        raise RuntimeError(f"Zernio lehnte den Post ab (HTTP {st})")
    antwort = _annahme(d) if st in (200, 201, 202) else None
    if not antwort:
        _posted_setzen(schluessel, {"status_s1": "ausgang_unbekannt"}, ergaenzen=True, erwartet=marker)
        raise RuntimeError("Zernio-Ausgang unklar, vor erneutem Versand abgleichen")
    _posted_setzen(schluessel, {"status_s1": "gepostet", "antwort": antwort}, ergaenzen=True, erwartet=marker)
    return f"gepostet ({name})"


def entwurf_merken(nische, ordner):
    """S2 Trockenlauf (GF_POSTEN=0): dieselben harten Sperren wie vor dem Upload, dann Entwurf ins lokale Gedaechtnis
    (entwuerfe.json) statt posted.json. Kein Upload, kein Commit."""
    import serie
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    name = next((n for n, k in konten.items() if nische in k["nischen"] and k.get("aktiv")), None)
    s = json.loads((ordner / "script.json").read_text(encoding="utf-8")) if (ordner / "script.json").exists() else {}
    sperre, f0 = serie_sperre(nische, name, ordner, s)
    if sperre:
        return f"Posten aus (GF_POSTEN=0), Entwurf gesperrt (hart): {sperre}"
    serie.entwurf_merken(ordner.name, {"konto": name, "zeit": datetime.datetime.now().isoformat(timespec="seconds"),
                                       "titel": s.get("titel"), "hook": (s.get("zeilen") or [""])[0], "thema": s.get("thema", ""),
                                       "quelle": s.get("quelle", ""), "frame0_hash": f0, **serie_felder(s), "entwurf": True})
    return "Posten aus (GF_POSTEN=0), Entwurf gemerkt"


def _posted_setzen(schluessel, wert, ergaenzen=False, erwartet=None):
    """posted.json frisch von der Platte lesen (nach pull --rebase kann sie vom Remote kommen) und NUR den eigenen Eintrag aendern."""
    # os.replace allein verhindert kein Überschreiben zwischen zwei Lesern.
    # Stabile Sperrdatei im lokalen Ausgabeverzeichnis, Freigabe durch close
    # auch bei Prozessabbruch. Keine Wartezeit und kein erneuter Versand.
    lock = post.POSTED.parent / "out" / ".posted.lock"
    lock.parent.mkdir(exist_ok=True)
    with lock.open("a+b") as sperre:
        try:
            if os.name == "nt":
                import msvcrt
                sperre.seek(0)
                msvcrt.locking(sperre.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            raise RuntimeError("Termin-Kennzeichen in Bearbeitung, Ausgang abgleichen") from e
        _marker_schreiben(schluessel, wert, ergaenzen, erwartet)


def _marker_schreiben(schluessel, wert, ergaenzen, erwartet):
    p = _marker()
    if erwartet is not None and p.get(schluessel) != erwartet:
        raise RuntimeError("Termin-Kennzeichen geändert, Ausgang unklar")
    if wert is None:
        p.pop(schluessel, None)
    elif ergaenzen:
        p[schluessel].update(wert)
    else:
        if schluessel in p or _termin_belegt(wert.get("termin_id"), p):
            raise RuntimeError("Termin oder Ordner bereits belegt")
        p[schluessel] = wert
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", dir=post.POSTED.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(p, tmp, indent=1, ensure_ascii=False)
    os.replace(tmp.name, post.POSTED)


def _norm(t):
    import re
    return re.sub(r"[^a-z0-9äöüß]+", " ", str(t or "").lower()).strip()


def duplikat(posted, konto, ordner, s):
    """S1: gleiches Video, Thema, Titel oder gleiche Quelle schon auf diesem Konto (auch nur angemeldet) -> Grund, sonst None."""
    schluessel = ordner.relative_to(ROOT).as_posix()
    for k, v in posted.items():
        if k.replace("\\", "/") == schluessel:
            return f"Duplikat-Ordner: {ordner.name}"
        if v.get("konto") != konto:
            continue
        for feld in ("thema", "titel", "quelle"):
            neu, alt = _norm(s.get(feld)), _norm(v.get(feld))
            if neu and neu == alt:
                return f"Duplikat-{feld.capitalize()}: {neu[:80]}"
    return None


def zustand_sichern(nachricht):
    """S1: posted.json sofort committen und pushen - nur in GitHub Actions, lokal nie."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    import subprocess
    git = lambda *a: subprocess.run(["git", "-c", "user.name=geschaeftsfuehrer-bot", "-c", "user.email=bot@users.noreply.github.com",
                                     *a], cwd=ROOT.parent, capture_output=True, text=True)
    if git("add", "gf/posted.json").returncode or git("commit", "-qm", nachricht).returncode:
        raise RuntimeError("Duplikat-Kennzeichen nicht committet -> kein Upload")
    for _ in range(3):   # andere Zustandsdateien sind ungestaged geaendert -> --autostash
        if git("pull", "-q", "--rebase", "--autostash").returncode == 0 and git("push", "-q").returncode == 0:
            return
    raise RuntimeError("Duplikat-Kennzeichen nicht gepusht -> kein Upload")


# ------------------------------------------------------------------ Bericht
def _tag(datum):
    f = LOG / f"{datum}.jsonl"
    zeilen = []
    if f.exists():
        for z in f.read_text(encoding="utf-8").splitlines():
            try:
                zeilen.append(json.loads(z))
            except ValueError:
                pass
    return zeilen


def _noten(zeilen):
    return [z["note"] for z in zeilen if z.get("ereignis") == "video" and isinstance(z.get("note"), (int, float))]


def _push(titel, text):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print(f"  (ohne NTFY_TOPIC kein Push: {titel})")
        return False
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{topic}", text.encode(),
                                                      {"Title": titel, "Tags": "rotating_light"}), timeout=15)
        return True
    except Exception as e:
        print(f"  ntfy-Push fehlgeschlagen: {str(e)[:100]}")
        return False


REPO_GRENZE_MB = 500   # Nico 12.12.: ab hier Archiv in eigenes Repo/eigenen Branch auslagern


def repo_groesse():
    """Nico 12.12.: Sonntagsbericht nennt die Repo-Groesse (git count-objects -vH); ab 500 MB Vorschlag zum Auslagern."""
    import subprocess
    try:
        r = subprocess.run(["git", "count-objects", "-v"], cwd=ROOT.parent, capture_output=True, text=True, timeout=30)
        w = dict(z.split(": ", 1) for z in r.stdout.splitlines() if ": " in z)
        mb = (int(w.get("size", 0)) + int(w.get("size-pack", 0))) / 1024   # Werte in KiB
    except Exception as e:
        return f"Repo-Groesse: nicht messbar ({str(e)[:60]})"
    text = f"Repo-Groesse: {mb:.1f} MB (git count-objects)"
    if mb >= REPO_GRENZE_MB:
        text += (f". UEBER {REPO_GRENZE_MB} MB -> Vorschlag: gf/archiv in ein eigenes Repo oder einen eigenen Branch auslagern "
                 "(Kalibrierung liest dann von dort)")
    return text


def kalibrierung_stand():
    """Nico 12.12.: taeglich im Bericht, ob die letzte Kalibrierung den Schalter noten_sperre_aktiv erlauben wuerde (Abstand >= 1,5)."""
    for f in (GF_VAULT / "kalibrierung.json", ROOT / "kalibrierung.json"):
        if f.exists():
            k = json.loads(f.read_text(encoding="utf-8"))
            teile = [(f"{konto}: Top {e.get('top')} / Flop {e.get('flop')} -> Abstand {e.get('abstand')} -> Schalter "
                      + ("ERLAUBT" if e.get("ok") else "nicht erlaubt")) if "abstand" in e
                     else f"{konto}: {e.get('grund', 'kein Ergebnis')} -> Schalter nicht erlaubt" for konto, e in (k.get("ergebnis") or {}).items()]
            aktiv = {n: c.get("noten_sperre_aktiv", False) for n, c in auto.NICHEN.items() if isinstance(c, dict) and "mindestnote" in c}
            return f"Kalibrierung {k.get('stand')}: " + "; ".join(teile) + f". Noten-Sperre aktiv: {aktiv}"
    return "Kalibrierung: noch kein Ergebnis (gf/kalibrieren.py lokal ausfuehren)"


def ueberwachung(datum=None, pushen=True):
    """S1-Ereignisquote erhalten. Terminalarm nur bei vollständiger Zuordnung."""
    import statistics
    tag = datetime.date.fromisoformat(datum or HEUTE)
    zeilen = _tag(tag.isoformat())
    videos = [z for z in zeilen if z.get("ereignis") == "video"]
    fehler = [z for z in zeilen if z.get("ereignis") == "fehler"]
    gesperrt = [v for v in videos if not str(v.get("post", "")).startswith(("gepostet", "Posten aus", "kein aktives Konto"))]   # gesperrt, Duplikat, Limit
    anzahl = len(videos) + len(fehler)
    pause = {n for n in ("geschichte", "ai-tricks") if pausiert(n)}   # pausierte Kanäle sind kein Ausfall
    bilanz = termine.bilanz({t: r for t, r in termine.tagesplan(tag).items() if t.split("|")[1] not in pause},
                            [z for z in zeilen if z.get("nische") not in pause])
    ausgelassen = len(gesperrt) + len(fehler)
    anteil = ausgelassen / anzahl if anzahl else 0
    noten = _noten(zeilen)
    vorher = _noten(_tag((tag - datetime.timedelta(days=1)).isoformat())) + _noten(_tag((tag - datetime.timedelta(days=2)).isoformat()))
    med, med_vorher = (statistics.median(noten) if noten else None), (statistics.median(vorher) if vorher else None)
    ausweich = [v for v in videos if v.get("ausweichstimme")]
    schwach = [v for v in videos if v.get("note_unter_mindest") or v.get("skript_note_unter_mindest")]
    luecke = bilanz["ausfallquote"] is None
    prozent = f"{round(anteil * 100)} %" if anzahl else "keine Laufdaten"
    text = (f"S1-Ueberwachung {tag}. {termine.bericht(bilanz)}\n"
            f"Technische Ereignisquote ({anzahl} Ereignisse), davon ausgelassen {ausgelassen} ({prozent}: "
            f"{len(gesperrt)} gesperrt/Duplikat/Limit, {len(fehler)} Fehler). Noten {sorted(noten)}"
            + (f", Median {med} (2 Vortage: {med_vorher})" if med is not None else "") + "."
            + (f" Ausweichstimme {len(ausweich)}x." if ausweich else "")
            + (f" Skript- oder Videonote fehlt oder liegt unter Mindestnote {len(schwach)}x." if schwach else "")
            + "".join(f"\n- FEHLER {z.get('nische')}: {str(z.get('fehler'))[:160]}" for z in fehler)
            + "".join(f"\n- HARTE SPERRE {v.get('nische')}: {str(v.get('post'))[:200]}" for v in videos if "harte Sperre" in str(v.get("post"))))
    if luecke:
        text += "\nDatenlücke: Terminbelege fehlen oder widersprechen sich. Dispatch und Laufdaten prüfen. Kein Terminalarm berechenbar."
    text += "\n" + kalibrierung_stand()
    if tag.isoweekday() == 7:   # Sonntagsbericht
        text += "\n" + repo_groesse()
    alarme = []
    if bilanz["ausfallquote"] is not None and bilanz["ausfallquote"] > 0.5:
        alarme.append(("S1: mehr als 50 % Slots ausgelassen", termine.bericht(bilanz)))
    if med is not None and med_vorher is not None and med - med_vorher > 1:
        alarme.append(("S1: Kritiker-Inflation?", f"Noten-Median {med_vorher} -> {med} in 2 Tagen. Kritiker pruefen (kalibrieren.py)."))
    if pushen:
        for titel, msg in alarme:
            _push(titel, msg)
    log("ueberwachung", anteil_ausgelassen=round(anteil, 2) if anzahl else None, datenluecke=luecke, bezug="Ereignisse", termine=bilanz,
        noten=noten, median=med, median_vorher=med_vorher,
        alarme=[a[0] for a in alarme])
    print(text if os.environ.get("GITHUB_ACTIONS") != "true" else f"S1-Ueberwachung: {len(alarme)} Alarm(e)")   # oeffentliche Logs
    if luecke and os.environ.get("GITHUB_ACTIONS") == "true":
        print("::warning::S1 Datenlücke bei Terminbelegen. Terminalarm offen.")
    return text, alarme


def bericht():
    ueber, _ = ueberwachung()
    text = f"## Tagesbericht {HEUTE}\n\n" + ueber + wochenbrief.bericht(_tag(HEUTE))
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


def _ausfall_sicher():
    """Die Alarmprüfung darf den Lauf nie zusätzlich abbrechen."""
    try:
        ausfall_pruefen()
    except Exception as e:
        print(f"  Ausfall-Alarm nicht geprueft: {str(e)[:100]}")


if __name__ == "__main__":
    a = sys.argv[1:] or ["plan"]
    sys.stdout.reconfigure(line_buffering=True)   # Log-Datei zeigt den Fortschritt sofort (12.12.: Lauf wirkte "haengend")
    try:
        if a[0] != "bericht":  # Deterministischer Bericht auch bei Anbieterausfall.
            auto.freellm_bereit()
    except RuntimeError as e:
        print(str(e))
        if a[0] == "produziere" and len(a) > 1:
            log("fehler", nische=a[1], fehler=str(e)[:300], **laufdaten(a[1], 1))
        else:
            log("fehler", nische=a[0], fehler=str(e)[:300])
        if a[0] == "produziere":
            _ausfall_sicher()
        raise SystemExit(1)
    try:   # Review 12.12.: jede unerwartete Ausnahme -> Fehlerzeile im Tagesbericht + Exit 1 (nie still)
        {"plan": plan, "bericht": bericht, "lernen": lernen}.get(a[0], lambda: produziere(a[1]))()
    except SystemExit:
        raise
    except Exception as e:
        log("fehler", nische=a[1] if len(a) > 1 else a[0], fehler=f"unerwartet: {str(e)[:300]}")
        traceback.print_exc()
        raise SystemExit(1)
    finally:   # auch nach einem Slot-Fehler
        if a[0] in ("produziere", "bericht"):
            _ausfall_sicher()
