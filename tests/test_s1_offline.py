"""S1-Tests ohne Netz: Duplikat (a), Sperre (b), Kritiker != Autor, Stimmen-Budget, Ueberwachung.
Isoliert: posted.json wird vorher gesichert und am Ende byte-genau zurueckgeschrieben; Upload/API sind Attrappen."""
import hashlib, json, os, pathlib, shutil, sys, tempfile, types

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"      # selbst ein Fehler im Test kann nichts posten
os.environ.pop("NTFY_TOPIC", None)
sys.stdout.reconfigure(encoding="utf-8")
GF = pathlib.Path(__file__).resolve().parent.parent / "gf"
sys.path.insert(0, str(GF))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)   # keine Zahlen-Abfrage im Test
import auto, gf, kritiker_check, kritiker_video, post, stimmen, tryai_tricks  # noqa: E402
ECHT = sorted((GF / "out").glob("*/*/video.mp4"))   # echte, lokal gerenderte Videos fuer Hash-/Mess-Tests

POSTED = post.POSTED
SICHERUNG = POSTED.read_bytes()
HASH = hashlib.sha256(SICHERUNG).hexdigest()
TMP = pathlib.Path(tempfile.mkdtemp(prefix="s1test_"))
kritiker_check.ARCHIV = TMP / "archiv_gesamt"   # Test darf nie ins echte gf/archiv schreiben
ok_zahl = 0


def pruef(bed, text):
    global ok_zahl
    print(("  OK   " if bed else "  FAIL ") + text)
    assert bed, text
    ok_zahl += 1


def ordner_mit(name, thema, titel, quelle):
    o = gf.ROOT / "out" / "_s1test" / name
    o.mkdir(parents=True, exist_ok=True)
    (o / "script.json").write_text(json.dumps({"titel": titel, "thema": thema, "quelle": quelle, "zeilen": ["Hook " + name]}), encoding="utf-8")
    (o / "caption.txt").write_text("cap\n", encoding="utf-8")
    shutil.copy(ECHT[len(list((gf.ROOT / "out" / "_s1test").iterdir())) % len(ECHT)], o / "video.mp4")
    return o


try:
    print(f"posted.json gesichert: {len(SICHERUNG)} Bytes, sha256 {HASH[:12]}")
    # ------------------------------------------------------------ (a) Duplikat
    print("\n(a) Duplikat-Test")
    os.environ["GF_POSTEN"] = "1"
    gf.log = lambda *a, **k: None
    POSTED.write_text("{}", encoding="utf-8")
    hochgeladen = []

    def fake_hochladen(video):
        p = json.loads(POSTED.read_text(encoding="utf-8"))
        eintrag = next(v for k, v in p.items() if k.endswith(video.parent.name))
        hochgeladen.append(eintrag.get("status_s1"))
        return "https://fake/" + video.parent.name

    post.hochladen = fake_hochladen
    post.api = lambda m, p, d=None: (200, {"_id": "fake", "status": "ok"})
    o1 = ordner_mit("v1", "Die Tunguska-Explosion", "Tunguska 1908", "https://de.wikipedia.org/wiki/Tunguska")
    r1 = gf.poste("geschichte", o1)
    print("  1. Video:", r1)
    pruef(not r1.startswith("Duplikat"), "erstes Video wird gepostet")
    pruef(hochgeladen == ["upload_laeuft"], "Kennzeichen stand VOR dem Upload in posted.json (status upload_laeuft)")
    o2 = ordner_mit("v2", "die tunguska-explosion!", "Anderer Titel", "https://andere.quelle")
    r2 = gf.poste("geschichte", o2)
    print("  2. Video, gleiches Thema:", r2)
    pruef(r2.startswith("Duplikat-Thema"), "gleiches Thema -> zweites gesperrt")
    r3 = gf.poste("geschichte", ordner_mit("v3", "Neues Thema", "Tunguska 1908", "https://x"))
    print("  3. Video, gleicher Titel:", r3)
    pruef(r3.startswith("Duplikat-Titel"), "gleicher Titel -> gesperrt")
    r4 = gf.poste("geschichte", ordner_mit("v4", "Noch ein Thema", "Neuer Titel", "https://de.wikipedia.org/wiki/Tunguska"))
    print("  4. Video, gleiche Quelle:", r4)
    pruef(r4.startswith("Duplikat-Quelle"), "gleiche Quelle -> gesperrt")
    r5 = gf.poste("geschichte", o1)
    print("  5. derselbe Ordner nochmal:", r5)
    pruef(r5.startswith("Duplikat-Ordner"), "gleicher Ordner -> gesperrt")
    post.api = lambda m, p, d=None: (500, {"error": "kaputt"})
    o6 = ordner_mit("v6", "Thema sechs", "Titel sechs", "https://sechs")
    try:   # seit Review 2: Zernio-Ablehnung = Fehler-Abbruch (Exit 1 + Fehlerzeile), kein stiller Rueckgabetext
        r6 = gf.poste("geschichte", o6)
    except RuntimeError as e:
        r6 = e
    p = json.loads(POSTED.read_text(encoding="utf-8"))
    print("  6. API lehnt ab:", repr(r6))
    pruef(isinstance(r6, RuntimeError) and "Zernio lehnte" in str(r6), "abgelehnter Post -> RuntimeError (Fehler-Abbruch)")
    pruef(not any(k.endswith("v6") for k in p), "abgelehnter Post -> Kennzeichen wieder entfernt")
    pruef(sum(1 for v in p.values() if v.get("status_s1") == "gepostet") == 1, "genau 1 Eintrag 'gepostet' in posted.json")

    # ------------------------------------------------------------ (b) Sperre bei Note 6
    print("\n(b) Sperr-Test: kuenstliche Note 6")
    o = TMP / "sperr"
    o.mkdir()
    (o / "video.mp4").write_bytes(b"v0")
    umbauten = []

    def neu_bauen(probleme):
        umbauten.append(probleme)
        (o / "video.mp4").write_bytes(f"v{len(umbauten)}".encode())

    urteil, prot = kritiker_video.umbau_schleife(o, lambda: {"note": 6, "probleme": ["Hook zu klein"]}, neu_bauen, 8)
    print("  Noten je Runde:", [r["note"] for r in prot], "| Umbauten:", len(umbauten))
    pruef(len(prot) == 4 and len(umbauten) == 3, "max. 4 Runden (1 Schnitt + 3 Umbauten)")
    pruef(umbauten[0] == "Hook zu klein", "Autor bekommt die Kritik")
    sperrt = kritiker_video.sperre_pruefen(o, urteil["note"], 8, aktiv=False)
    pruef(not sperrt and not (o / "SPERREN").exists() and (o / "NOTE_UNTER_MINDEST").exists(),
          "Schalter AUS (Standard): Note 6 sperrt nicht, nur Markierung")
    sperrt = kritiker_video.sperre_pruefen(o, urteil["note"], 8, aktiv=True)
    pruef(sperrt and (o / "SPERREN").exists(), "Schalter AN: Note 6 -> SPERREN-Datei")
    print("  SPERREN:", (o / "SPERREN").read_text(encoding="utf-8").strip())
    # gf.produziere mit diesem Ergebnis: poste() darf nicht aufgerufen werden
    out = TMP / "out"
    (out / "geschichte" / "x").mkdir(parents=True)
    shutil.copy(o / "SPERREN", out / "geschichte" / "x" / "SPERREN")
    (out / "geschichte" / "x" / "script.json").write_text(json.dumps({"video_note": 6, "noten_runden": prot}), encoding="utf-8")
    auto.OUT, auto.STATE = out, TMP / "state.json"
    gf.PLAN = TMP / "plan.json"
    ereignisse = []
    gf.log = lambda e, **d: ereignisse.append((e, d))
    gf.poste = lambda *a: (_ for _ in ()).throw(AssertionError("poste() bei gesperrtem Video aufgerufen!"))
    import team
    team.bauen = lambda n, b: ("Testvideo", {"ok": True}, True)
    gf.produziere("geschichte")
    video = [d for e, d in ereignisse if e == "video"][0]
    print("  Log-Eintrag:", video["post"], "| noten_runden", video["noten_runden"])
    pruef(video["post"].startswith("gesperrt (Note 6"), "kein Post, Grund im Log")
    # Kritiker beim ersten Schnitt weg -> Slot-Fehler
    try:
        kritiker_video.umbau_schleife(o, lambda: None, neu_bauen, 8)
        pruef(False, "Kritiker None muss Fehler werfen")
    except RuntimeError as e:
        pruef("Slot-Fehler" in str(e), f"Kritiker None -> RuntimeError ({e})")
    # Slot-Fehler in produziere -> Exit != 0 und Fehlerzeile
    team.bauen = lambda n, b: (_ for _ in ()).throw(RuntimeError("Video-Kritiker nicht erreichbar"))
    ereignisse.clear()
    try:
        gf.produziere("geschichte")
        pruef(False, "produziere muss abbrechen")
    except SystemExit as e:
        pruef(e.code == 1 and ereignisse[0][0] == "fehler", f"Slot-Fehler -> Exit {e.code} + Log 'fehler'")

    # ------------------------------------------------------------ Kritiker != Autor
    print("\nKritiker-Modell != Autor-Modell")
    def g(text, b64):
        kritiker_video.LETZTES_MODELL[0] = "gemini-flash-lite-latest"; return '{"P6": {"ok": true, "warum": "x"}}'

    def f(text, b64):
        kritiker_video.LETZTES_MODELL[0] = "gemini-robotics-er-2-preview"; return '{"P6": {"ok": true, "warum": "y"}}'

    kritiker_video._gemini, kritiker_video._freellm = g, f
    bild = TMP / "b.jpg"; bild.write_bytes(b"jpg")
    auto.GENUTZTE_MODELLE.clear(); auto.GENUTZTE_MODELLE.update({"gpt-oss-120b"})
    u, m = kritiker_check._vision("t", bild, warten=False)
    pruef(m == "gemini-flash-lite-latest", "fremdes Modell -> Urteil zaehlt")
    auto.GENUTZTE_MODELLE.add("gemini-flash-lite-latest")
    u, m = kritiker_check._vision("t", bild, warten=False)
    pruef(m == "gemini-robotics-er-2-preview", "Gemini schrieb mit -> zweiter Kritiker")
    auto.GENUTZTE_MODELLE.add("gemini-robotics-er-2-preview")
    u, m = kritiker_check._vision("t", bild, warten=False)
    pruef(u is None, "alle Kritiker = Autor-Modelle -> kein Urteil (-> Slot-Fehler, kein Post)")
    auto.GENUTZTE_MODELLE.clear()

    print("\nPruef-Kritiker (echtes Video, Bild-Modell gemockt)")
    (TMP / "pk").mkdir(); shutil.copy(ECHT[0], TMP / "pk" / "video.mp4")
    antworten = iter(['{"P6": {"ok": true, "warum": "Hook gross"}, "P7": {"ok": false, "warum": "Themen-Etikett"}, '
                      '"P8": {"ok": true, "warum": "passt"}, "P9": {"ok": true, "warum": "lesbar"}, "P10": {"ok": false, "warum": "nur Frage"}}',
                      '{"urteil": "schlechter", "warum": "langsamer Einstieg"}'])
    kritiker_video._gemini = lambda t, b: (kritiker_video.LETZTES_MODELL.__setitem__(0, "gemini-flash-lite-latest"), next(antworten))[1]
    u = kritiker_check.pruefen(TMP / "pk", "Fotos in Kunst", "Mach aus Fotos Kunst", "ai-tricks",
                               frueher=[{"hook": "Mach aus Fotos Kunst mit KI", "thema": "x", "titel": "alt"}], warten=False)
    print("  Messung:", u["messung"]); print("  Punkte:", {k: p["ok"] for k, p in u["punkte"].items()}, "| Vergleich:", u["vergleich"])
    erwartet = round(10 * u["bestanden"] / 10 - (1 if u["vergleich"] else 0), 1)
    pruef(u["note"] == max(0, erwartet), f"Note = 10*bestanden/10 + Vergleich ({u['note']})")
    pruef(not u["punkte"]["P5"]["ok"], "P5: aehnlicher Hook zu frueherem Post erkannt")
    pruef(any(p.startswith("P10") for p in u["probleme"]), "Kritik an den Autor nennt konkrete Punkte")

    print("\nHarte Sperren (echte Videos)")
    h = kritiker_check.frame0_hash(ECHT[0])
    g1, _ = kritiker_check.harte_sperren(ECHT[0], "neuer hook ganz anders", "neues thema", [{"frame0_hash": h, "titel": "gleich"}])
    pruef(g1 and "Frame 0" in g1, f"gleiches Frame 0 -> gesperrt ({g1})")
    g2, _ = kritiker_check.harte_sperren(ECHT[0], "neuer hook ganz anders", "neues thema",
                                         [{"frame0_hash": kritiker_check.frame0_hash(ECHT[-1]), "hook": "voellig fremd", "titel": "andere"}])
    pruef(g2 is None, f"anderes Video, anderer Hook -> frei (Abstand {kritiker_check.hash_abstand(h, kritiker_check.frame0_hash(ECHT[-1]))}/256)")
    g3, _ = kritiker_check.harte_sperren(ECHT[-1], "Diese eine Zeile macht ChatGPT besser", "x", [{"hook": "Diese eine Zeile macht ChatGPT viel besser", "titel": "alt"}])
    pruef(g3 and "Hook" in g3, f"aehnlicher Hook -> gesperrt ({g3})")
    print("  Anker im Prompt:", "deserve 5-6" in pathlib.Path(tryai_tricks.__file__).read_text(encoding="utf-8"))
    pruef("deserve 5-6" not in pathlib.Path(tryai_tricks.__file__).read_text(encoding="utf-8"), "Anker 'Most videos deserve 5-6' entfernt")
    pruef(tryai_tricks._kurz("- • Punkt eins und " + "x" * 50, 20).endswith(" …"), "_kurz: Zeichen wieder korrekt (kein Mojibake)")

    # ------------------------------------------------------------ Stimmen-Budget
    print("\nStimmen-Budget")
    import elevenlabs
    aufrufe = []
    elevenlabs.tts = lambda *a: aufrufe.append(1) or (_ for _ in ()).throw(AssertionError("ElevenLabs aufgerufen!"))
    stimmen.sprechfassung = lambda z, motor, s, o, stil="": (TMP / f"{motor}.wav", [(0, 1, "a")])
    stimmen.subprocess = types.SimpleNamespace(run=lambda *a, **k: None)
    cfg = {"elevenlabs": {"voice_id": "x", "name": "Ben"}, "gemini_stimme": "Puck"}
    w, art, krit = stimmen.stimme(["a"], cfg, TMP, "t", skript_note=7)
    print("  Skript-Note 7 ->", art, "|", stimmen.LETZTE_INFO)
    pruef(not aufrufe and art == "gemini" and stimmen.LETZTE_INFO["ausweichstimme"] == "skript_note_unter_8"
          and stimmen.LETZTE_INFO["skript_note"] == 7, "Note 7 -> kein ElevenLabs, Ausweichstimme markiert (Code ohne Zahl, Note separat)")
    w, art, krit = stimmen.stimme(["a"], cfg, TMP, "t", skript_note=None)
    pruef(not aufrufe and stimmen.LETZTE_INFO["ausweichstimme"], "keine Skript-Note -> kein ElevenLabs")
    import importlib
    el = importlib.reload(elevenlabs)
    el.VERBRAUCH = TMP / "el.json"
    import datetime, time
    el.VERBRAUCH.write_text(json.dumps({datetime.date.today().isoformat(): 1000}), encoding="utf-8")
    heute, budget = el.tagesbudget(31500 - 1000, {"next_character_count_reset_unix": time.time() + 10 * 86400})
    print(f"  Rest 30500 (davon heute 1000 verbraucht), Reserve 1500, 10 Tage -> Tageslimit {budget}, heute {heute}")
    pruef(budget == 3000, "Tageslimit = (Rest zu Tagesbeginn - Reserve) / Tage bis Reset")

    # ------------------------------------------------------------ Aufgabe 1: JSON-Liste statt Objekt (Try-AI-Absturz 12.12.)
    print("\nJSON-Liste statt Objekt")
    import team
    llm_alt = auto.llm
    antworten = []
    auto.llm = lambda prompt, system=None, model=None: antworten.pop(0)
    try:
        antworten[:] = ['[{"probleme": [{"zeile": 1, "warum": "x"}]}]']
        r = team.ruf("Ehrlichkeits-Pruefer", "p", "ai-tricks", {}, key="probleme", mit_skills=False)
        print("  [ {...} ] ->", r)
        pruef(isinstance(r, dict) and r.get("probleme"), "Liste mit Objekt -> Objekt (kein AttributeError bei .get)")
        antworten[:] = ['["a", "b"]', '{"zeilen": ["x"]}']
        r = team.ruf("Autor", "p", "ai-tricks", {}, key="zeilen", mit_skills=False)
        pruef(r == {"zeilen": ["x"]}, "Liste ohne Objekt -> neuer Versuch, dann Objekt")
        antworten[:] = ['[{"a": 1}, {"zeilen": ["y"]}]']
        pruef(team.ruf("Autor", "p", "ai-tricks", {}, key="zeilen", mit_skills=False) == {"zeilen": ["y"]},
              "Liste mit mehreren Objekten -> das mit dem gesuchten Schluessel")
        pruef(tryai_tricks._gueltig([{"zeilen": []}]) is False and tryai_tricks._gueltig({"zeilen": "kein array"}) is False,
              "_gueltig: Liste/kaputtes Feld -> ungueltig statt Absturz")
    finally:
        auto.llm = llm_alt

    # ------------------------------------------------------------ Aufgabe 2: Echoes ohne Quelle -> anderes Thema
    print("\nEchoes: keine belastbare Quelle -> Ersatzthema")
    rech_alt, wahl_alt, bisher_alt = team.recherche, team.themen_wahl, list(team.BISHER)
    try:
        def fake_recherche(thema, nische, cfg):
            if "Taured" in thema:
                raise RuntimeError(f"keine belastbare Quelle fuer: {thema}")
            return "https://en.wikipedia.org/wiki/Levelland_UFO_case", "QUELLE"
        team.recherche, team.themen_wahl = fake_recherche, lambda n, c: "Levelland UFO case"
        r = team.recherche_mit_ersatz("The 1954 Man from Taured", "geschichte", {})
        print("  ->", r[0])
        pruef(r == ("Levelland UFO case", "https://en.wikipedia.org/wiki/Levelland_UFO_case", "QUELLE"), "ohne Quelle -> Ersatzthema mit Quelle")
        pruef("the 1954 man from taured" in team.BISHER, "verworfenes Thema in BISHER (kein zweiter Versuch)")
        team.themen_wahl = lambda n, c: "Noch ein Taured-Thema"
        try:
            team.recherche_mit_ersatz("Man from Taured", "geschichte", {}, versuche=3); fehler = None
        except RuntimeError as e:
            fehler = e
        pruef(fehler is not None and "keine belastbare Quelle" in str(fehler), "nach 3 Themen ohne Quelle -> sichtbarer Fehler")
        team.themen_wahl = lambda n, c: None
        try:
            team.recherche_mit_ersatz("Man from Taured", "geschichte", {}); fehler = None
        except RuntimeError as e:
            fehler = e
        pruef(fehler is not None and "kein Thema" in str(fehler), "Pool leer -> sichtbarer Fehler")
        def kaputt(thema, nische, cfg):
            raise RuntimeError("Wikipedia down")
        team.recherche = kaputt
        try:
            team.recherche_mit_ersatz("X", "geschichte", {}); fehler = None
        except RuntimeError as e:
            fehler = e
        pruef(str(fehler) == "Wikipedia down", "anderer Fehler wird nicht verschluckt")
    finally:
        team.recherche, team.themen_wahl = rech_alt, wahl_alt
        team.BISHER[:] = bisher_alt

    # ------------------------------------------------------------ Aufgabe 4: Archiv Frame 0 + Raster, Kalibrierung ohne Videodatei
    print("\nArchiv (Frame 0 + Raster) und Kalibrierung daraus")
    import kalibrieren
    archiv_alt = kritiker_check.ARCHIV
    kritiker_check.ARCHIV = TMP / "archiv"
    kalib_work = kalibrieren.ROOT / "work" / "kalib" / "o_testarchiv"
    try:
        o = TMP / "2026-12-12_test-archiv"
        o.mkdir()
        shutil.copy(ECHT[0], o / "video.mp4")
        (o / "script.json").write_text(json.dumps({"titel": "Archivtest", "thema": "T", "zeilen": ["Sag das NIEMALS zu ChatGPT", "b"]}),
                                       encoding="utf-8")
        a = kritiker_check.archivieren(o, "ai-tricks")
        meta = json.loads((a / "meta.json").read_text(encoding="utf-8"))
        groesse = sum(f.stat().st_size for f in a.iterdir())
        print(f"  {a.name}: {sorted(f.name for f in a.iterdir())}, {groesse // 1024} KB, Messung {meta['messung']}")
        pruef(a.name == "2026-12-12_test-archiv" and {f.name for f in a.iterdir()} == {"frame0.jpg", "raster.jpg", "meta.json"},
              "Archiv gf/archiv/<datum>_<slug>/ mit frame0.jpg, raster.jpg, meta.json")
        pruef(groesse < 400 * 1024, f"klein: {groesse // 1024} KB < 400 KB")
        pruef(meta["hook"] == "Sag das NIEMALS zu ChatGPT" and meta["frame0_hash"] == kritiker_check.frame0_hash(o / "video.mp4")
              and meta["messung"] == kritiker_check.messen(o / "video.mp4"), "meta: Hook, Frame-0-Hash, Messwerte P1-P4")
        v = {"id": "testarchiv", "nische": "ai-tricks", "hook": "sag das niemals  zu chatgpt", "titel": "Archivtest"}
        e, quelle = kalibrieren.archiv_eintrag(v, {})
        pruef(e == a and quelle == "archiv", "kalibrieren findet den Archiv-Eintrag ueber den Hook (ohne Videodatei)")
        e2, quelle2 = kalibrieren.archiv_eintrag({**v, "hook": "ganz anderer hook"}, {})
        pruef(e2 is None and "nicht archiviert" in quelle2, f"unbekannter Hook -> ehrlicher Grund ({quelle2})")
        antworten = iter(['{"P6": {"ok": true, "text": "SAG DAS NIEMALS", "warum": "gross"}, "P7": {"ok": true, "warum": "Warnung"}, '
                          '"P8": {"ok": true, "warum": "passt"}, "P9": {"ok": true, "warum": "lesbar"}, "P10": {"ok": false, "text": "", "warum": "keiner"}}',
                          '{"urteil": "gleich", "warum": "aehnlich"}'])
        kritiker_video._gemini = lambda t, b: (kritiker_video.LETZTES_MODELL.__setitem__(0, "gemini-flash-lite-latest"), next(antworten))[1]
        note, info = kalibrieren.bewerten(v, e)
        print(f"  Kalibrier-Note aus Archiv: {note} | {info}")
        u = json.loads((kalib_work / "video_kritik.json").read_text(encoding="utf-8"))
        pruef(note is not None and u["messung"] == meta["messung"] and not (kalib_work / "video.mp4").exists(),
              "Kritiker bewertet aus Archiv-Bildern + gespeicherten Messwerten, ohne video.mp4")
        pruef(not (a / "_check.jpg").exists(), "Hilfsbilder landen in der Arbeitskopie, nicht im Archiv")
        quelltext = pathlib.Path(kalibrieren.__file__).read_text(encoding="utf-8")
        pruef("yt-dlp" not in quelltext and "subprocess" not in quelltext, "kalibrieren.py: kein yt-dlp, keine Downloads")
    finally:
        kritiker_check.ARCHIV = archiv_alt   # = TMP/archiv_gesamt
        shutil.rmtree(kalib_work, ignore_errors=True)

    # ------------------------------------------------------------ FreeLLMAPI-Vorpruefung + LLM-Zeitbudget (12.12.)
    print("\nFreeLLMAPI-Vorpruefung und LLM-Zeitbudget")
    import subprocess as _sp
    alt = (auto._freellm_antwortet, auto.FREELLM_EXE, auto.time.sleep, _sp.Popen, auto.env_key, auto._chat, auto.LLM_BUDGET_S)
    try:
        auto.env_key = lambda n: "x"
        auto.time.sleep = lambda s: None
        gestartet = []
        auto.subprocess.Popen = lambda *a, **k: gestartet.append(a[0])
        auto._freellm_antwortet = lambda timeout=5: True
        pruef(auto.freellm_bereit() is True and not gestartet, "laeuft -> kein Start")
        zustand = iter([False] + [False] * 3 + [True])
        auto._freellm_antwortet = lambda timeout=5: next(zustand)
        auto.FREELLM_EXE = str(GF / "gf.py")   # existierende Datei als Platzhalter, Popen ist gemockt
        pruef(auto.freellm_bereit() is True and len(gestartet) == 1, "tot -> genau einmal gestartet, dann bereit")
        auto._freellm_antwortet = lambda timeout=5: False
        uhr = iter(range(0, 1000, 5))
        zeit_alt = auto.time.time
        auto.time.time = lambda: next(uhr)
        try:
            auto.freellm_bereit(); fehler = None
        except RuntimeError as e:
            fehler = e
        finally:
            auto.time.time = zeit_alt
        print("  ->", fehler)
        pruef(fehler is not None and "nach 30 s keine Antwort" in str(fehler) and len(gestartet) == 2, "startet nicht -> klarer Abbruch nach 30 s")
        auto.FREELLM_EXE = str(TMP / "gibtsnicht.exe")
        try:
            auto.freellm_bereit(); fehler = None
        except RuntimeError as e:
            fehler = e
        pruef(fehler is not None and "nicht gefunden" in str(fehler), "Programm fehlt -> klarer Abbruch")
        def tot(*a, **k):
            raise OSError("Verbindung verweigert")
        auto._chat = tot
        auto.LLM_BUDGET_S = 50
        uhr = iter(range(0, 10000, 10))
        auto.time.time = lambda: next(uhr)
        try:
            auto.llm("p"); fehler = None
        except RuntimeError as e:
            fehler = e
        finally:
            auto.time.time = zeit_alt
        print("  ->", fehler)
        pruef(fehler is not None and "Zeitbudget" in str(fehler), "llm(): Zeitbudget statt endloser Wiederholungen")
    finally:
        (auto._freellm_antwortet, auto.FREELLM_EXE, auto.time.sleep, auto.subprocess.Popen, auto.env_key, auto._chat,
         auto.LLM_BUDGET_S) = alt

    # ------------------------------------------------------------ Ueberwachung
    print("\nUeberwachung")
    gf.log = lambda *a, **k: None
    gf.LOG = TMP / "log"; gf.LOG.mkdir()
    def tag(d, zeilen):
        (gf.LOG / f"{d}.jsonl").write_text("\n".join(json.dumps(z) for z in zeilen), encoding="utf-8")
    h = datetime.date.today()
    tag(h - datetime.timedelta(days=2), [{"ereignis": "video", "note": 6, "post": "ok"}])
    tag(h - datetime.timedelta(days=1), [{"ereignis": "video", "note": 6.5, "post": "ok"}])
    tag(h, [{"ereignis": "video", "note": 8, "post": "gepostet"}, {"ereignis": "video", "note": 6, "post": "gesperrt (Note 6 < 8)"},
            {"ereignis": "fehler", "nische": "ai-tricks", "fehler": "Video-Kritiker nicht erreichbar"},
            {"ereignis": "video", "note": 9, "post": "gesperrt (Note 7 < 8)", "ausweichstimme": "Skript-Note 7 < 8"}])
    text, alarme = gf.ueberwachung(h.isoformat(), pushen=False)
    pruef("ausgelassen 3 (75 %" in text and "FEHLER ai-tricks" in text, "Anteil ausgelassen + Fehlerzeile im Bericht")
    pruef([a[0] for a in alarme] == ["S1: mehr als 50 % Slots ausgelassen", "S1: Kritiker-Inflation?"], f"Alarme: {[a[0] for a in alarme]}")
    print(f"\nALLE {ok_zahl} PRUEFUNGEN BESTANDEN")
finally:
    POSTED.write_bytes(SICHERUNG)
    print(f"posted.json zurueck: sha256 {hashlib.sha256(POSTED.read_bytes()).hexdigest()[:12]} "
          f"({'identisch' if hashlib.sha256(POSTED.read_bytes()).hexdigest() == HASH else 'ABWEICHEND!'})")
    shutil.rmtree(gf.ROOT / "out" / "_s1test", ignore_errors=True)
    shutil.rmtree(TMP, ignore_errors=True)
