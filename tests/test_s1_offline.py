"""S1-Tests ohne Netz: Duplikat (a), Sperre (b), Kritiker != Autor, Stimmen-Budget, Ueberwachung.
Isoliert: posted.json wird vorher gesichert und am Ende byte-genau zurueckgeschrieben; Upload/API sind Attrappen."""
import hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, types

if not getattr(sys, "offline_guard", False):
    raise RuntimeError("Nur in der isolierten Testkopie aus tools/gf_offline.py")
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
import termine, tonabnahme
tonabnahme.REGISTER = TMP / "testbelege.json"
ok_zahl = 0


def pruef(bed, text):
    global ok_zahl
    print(("  OK   " if bed else "  FAIL ") + text)
    assert bed, text
    ok_zahl += 1


def ordner_mit(name, thema, titel, quelle, vorlage=None):
    o = gf.ROOT / "out" / "_s1test" / name
    o.mkdir(parents=True, exist_ok=True)
    (o / "script.json").write_text(json.dumps({"titel": titel, "thema": thema, "quelle": quelle, "zeilen": ["Hook " + name]}), encoding="utf-8")
    (o / "caption.txt").write_text("cap\n", encoding="utf-8")
    shutil.copy(vorlage or ECHT[len(list((gf.ROOT / "out" / "_s1test").iterdir())) % len(ECHT)], o / "video.mp4")
    video, audio = o / "video.mp4", o / "voice.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", str(audio)], check=True)
    profil = tonabnahme.profil("elevenlabs", {"elevenlabs": {"voice_id": "Test"}})
    script = o / "script.json"
    s = json.loads(script.read_text("utf-8"))
    s.update(stimme="elevenlabs", soll_motor="elevenlabs", stimmprofil=profil, soll_profil=profil)
    script.write_text(json.dumps(s), encoding="utf-8")
    beleg = dict(abgenommen=True, zeit="2026-12-17T17:00:00+01:00", kanal="geschichte",
                 motor="elevenlabs", profil=profil, stimme_sha256=hashlib.sha256(audio.read_bytes()).hexdigest(),
                 ton_sha256=tonabnahme.tonspur(video), stimmprobe="Test 0s", pausen="Test 1s",
                 untertitel="Test 2s", demo_oder_bildquelle="synthetisch", schluss="Test 34s")
    tonabnahme.REGISTER.write_text(json.dumps({hashlib.sha256(video.read_bytes()).hexdigest(): beleg}), encoding="utf-8")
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
        [eintrag] = [v for k, v in p.items() if v.get("status_s1") == "upload_laeuft"
                     and (GF / k / "video.mp4").read_bytes() == video]
        hochgeladen.append(eintrag.get("status_s1"))
        return "https://fake/probe"

    post.hochladen = fake_hochladen
    post.api = lambda m, p, d=None: (200, {"_id": "fake", "status": "ok"})
    o1 = ordner_mit("v1", "Die Tunguska-Explosion", "Tunguska 1908", "https://de.wikipedia.org/wiki/Tunguska")
    r1 = gf.poste("geschichte", o1)
    print("  1. Video:", r1)
    pruef(r1.startswith("gepostet"), "erstes Video wird gepostet")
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
    # Die drei flachen Offline-Fixtures haben fast denselben dHash; v6 braucht ein echt anderes Bild, sonst greift die Frame-0-Sperre
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=10", "-f", "lavfi", "-i",
                    "sine=frequency=300", "-t", "5", "-c:v", "libx264", str(TMP / "v6.mp4")], check=True)
    o6 = ordner_mit("v6", "Thema sechs", "Titel sechs", "https://sechs", vorlage=TMP / "v6.mp4")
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
    cfg = {"elevenlabs": {"voice_id": "x", "name": "Ben"}, "gemini_stimme": "Puck", "noten_sperre_aktiv": True}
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
        import datetime as _dt
        heute = _dt.date.today()
        o = TMP / f"{heute.isoformat()}_test-archiv"
        o.mkdir()
        shutil.copy(ECHT[0], o / "video.mp4")
        (o / "script.json").write_text(json.dumps({"titel": "Archivtest", "thema": "T", "zeilen": ["Sag das NIEMALS zu ChatGPT", "b"]}),
                                       encoding="utf-8")
        a = kritiker_check.archivieren(o, "ai-tricks")
        meta = json.loads((a / "meta.json").read_text(encoding="utf-8"))
        groesse = sum(f.stat().st_size for f in a.iterdir())
        print(f"  {a.name}: {sorted(f.name for f in a.iterdir())}, {groesse // 1024} KB, Messung {meta['messung']}")
        pruef(a.name == o.name and a.parent == kritiker_check.ARCHIV and {f.name for f in a.iterdir()} == {"frame0.jpg", "raster.jpg", "meta.json"},
              "Archiv gf/archiv/<datum>_<slug>/ mit frame0.jpg, raster.jpg, meta.json")
        breite = int(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width", "-of", "csv=p=0", str(a / "raster.jpg")],
                                    capture_output=True, text=True).stdout.strip())
        bilder_kb = ((a / "frame0.jpg").stat().st_size + (a / "raster.jpg").stat().st_size) / 1024
        pruef(breite == 720, f"Raster 720 px breit ({breite})")
        pruef(bilder_kb <= 80, f"Frame 0 + Raster {bilder_kb:.0f} KB <= 80 KB")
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
        # Nico 12.12.: nur gepostete ins Repo, gesperrte nur lokal (Videoordner, gitignored / Actions-Artefakt)
        shutil.rmtree(a)
        r_ges = gf._archivieren(o, "ai-tricks", gepostet=False)
        pruef(r_ges == "lokal:archiv" and (o / "archiv" / "raster.jpg").exists() and not any(kritiker_check.ARCHIV.glob("*/meta.json")),
              f"gesperrt -> nur Videoordner, nichts im Repo-Archiv ({r_ges})")
        r_post = gf._archivieren(o, "ai-tricks", gepostet=True)
        pruef(r_post == "repo:" + o.name and (kritiker_check.ARCHIV / o.name / "meta.json").exists(), f"gepostet -> Repo-Archiv ({r_post})")
        # 90 Tage: Aufraeumen + Kalibrierfenster
        alt_e = kritiker_check.ARCHIV / f"{(heute - _dt.timedelta(days=91)).isoformat()}_alt"
        grenz_e = kritiker_check.ARCHIV / f"{(heute - _dt.timedelta(days=90)).isoformat()}_grenze"
        for e_ in (alt_e, grenz_e):
            shutil.copytree(kritiker_check.ARCHIV / o.name, e_)
            m_ = json.loads((e_ / "meta.json").read_text(encoding="utf-8")); m_["hook"] = "Hook " + e_.name
            (e_ / "meta.json").write_text(json.dumps(m_), encoding="utf-8")
        pruef(kalibrieren.archiv_eintrag({**v, "hook": "Hook " + alt_e.name}, {})[0] is None
              and kalibrieren.archiv_eintrag({**v, "hook": "Hook " + grenz_e.name}, {})[0] == grenz_e,
              "Kalibrierung nutzt nur Eintraege der letzten 90 Tage")
        weg = kritiker_check.archiv_aufraeumen(heute=heute)
        print("  aufgeraeumt:", weg)
        pruef(weg == [alt_e.name] and grenz_e.exists() and (kritiker_check.ARCHIV / o.name).exists(), "Aufraeumen entfernt nur > 90 Tage")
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

    # ------------------------------------------------------------ Harte Code-Sperren (Nico 12.12.)
    print("\nHarte Code-Sperren: Messung, CTA, Umbau-Schleife")
    spanisch = next((v for v in ECHT if "spanisch-lernplan" in str(v)), None)
    if spanisch:   # Lauf 12.12.: alte Messung meldete den ersten Wechsel bei 25,8 s, Soll laut props: 2,2 / 12,2 / 25,8 / 32,2
        m = kritiker_check.messen(spanisch)
        print("  Try-AI-Video 12.12.:", m)
        pruef(abs(m["erster"] - 2.2) < 0.3 and all(any(abs(w - t) < 0.3 for w in m["wechsel"]) for t in (2.2, 12.2, 25.8, 32.2)),
              "Messung findet die weichen Uebergaenge (erster Wechsel 2,2 s statt 25,8 s)")
        pruef(m["laengste"] > 4, f"alte Vorlage: laengste Einstellung {m['laengste']} s -> harte Sperre greift")
    for t, soll in (("Kommentiere „PROMPT“ und ich schick dir die Vorlage", "PROMPT"), ("Comment FILE for part 2", "FILE"),
                    ("Welche Antwort ist besser, A oder B? Kommentiere!", None), ("Comment below: A or B?", None),
                    ("Was meinst du? Schreib es in die Kommentare", None)):
        pruef(kritiker_check.cta_wort(t) == soll, f"CTA {soll or 'ungueltig'}: {t[:40]}")
    gut_m = {"erster": 1.8, "laengste": 3.4, "dauer": 33.0}
    gut_p = {"hook": ["SAG DAS", "NIEMALS"]}
    gut_s = {"zeilen": ["Sag das niemals zu ChatGPT", "Kommentiere „PROMPT“ für die Vorlage"]}
    cfg_t = {"laenge": [20, 45]}
    pruef(kritiker_check.code_sperren(gut_m, gut_p, gut_s, cfg_t) == [], "alles erfuellt -> keine Sperre")
    codes = lambda m_, p_, s_: [v["code"] for v in kritiker_check.code_sperren(m_, p_, s_, cfg_t)]
    pruef(codes({**gut_m, "erster": 2.2}, gut_p, gut_s) == ["erster"], "erster Wechsel 2,2 s -> Sperre")
    pruef(codes({**gut_m, "laengste": 4.6}, gut_p, gut_s) == ["laengste"], "Bild steht 4,6 s -> Sperre")
    pruef(codes(gut_m, {"szenen": [{"art": "titel", "zeile1": "", "s": 0}]}, gut_s) == ["hook"], "kein Hook-Text in props -> Sperre")
    pruef(codes(gut_m, {"szenen": [{"art": "titel", "zeile1": "NIE WIEDER", "s": 0}]}, gut_s) == [], "TryStudio-Hook aus Szene 1 erkannt")
    pruef(codes(gut_m, gut_p, {"zeilen": ["x", "A oder B? Kommentiere!"]}) == ["cta"], "A/B-Ende -> CTA-Sperre")
    pruef(codes({**gut_m, "dauer": 52.0}, gut_p, gut_s) == ["laenge"], "52 s bei Grenze 20-45 -> Laengen-Sperre")

    uo = TMP / "umbau"; uo.mkdir()
    (uo / "video.mp4").write_bytes(b"v1")
    def schleife(fix_nach, codes_=("erster",)):
        runde, auftraege = [0], []
        def krit():
            runde[0] += 1
            return {"note": 9.0, "probleme": [], "runde": runde[0]}
        def sperren(u):
            return [] if u["runde"] > fix_nach else [{"code": c, "text": f"{c} verletzt"} for c in codes_]
        def neu(probleme):
            auftraege.append(probleme)
        u, prot = kritiker_video.umbau_schleife(uo, krit, neu, 8, sperren=sperren)
        return u, prot, auftraege
    u, prot, auftr = schleife(fix_nach=2)
    print("  Sperre bis Runde 2:", [(r["runde"], r["sperren"]) for r in prot], "| Auftrag:", auftr[0][:60])
    pruef(len(prot) == 3 and not u["harte_sperren"] and auftr[0].startswith("HARD RULE") and "erster verletzt" in auftr[0],
          "Note 9 reicht nicht: Umbau mit genau dem Fehler als Auftrag, bis die Sperre weg ist")
    u, prot, auftr = schleife(fix_nach=99)
    pruef(len(prot) == 4 and u["harte_sperren"], "nach 4 Runden weiter verletzt -> harte_sperren bleibt")
    (uo / "SPERREN").unlink(missing_ok=True)
    pruef(kritiker_video.sperre_pruefen(uo, 9.0, 8, aktiv=False, harte=u["harte_sperren"]) is True
          and "harte Sperre" in (uo / "SPERREN").read_text(encoding="utf-8"), "harte Sperre sperrt auch mit Noten-Schalter AUS")
    u, prot, auftr = schleife(fix_nach=99, codes_=("laenge",))
    pruef(len(prot) == 1 and u["harte_sperren"], "Laenge per Bild-Umbau nicht behebbar -> keine Umbau-Runden")

    # CTA-Umbau vor Stimme/Render: genau dieser Fehler als Auftrag, nach 4 Runden HarteSperre
    ruf_alt = team.ruf
    try:
        auftraege = []
        antw = iter(["Was meinst du?", "Kommentiere „PROMPT“ und ich schick dir die Vorlage", "Kommentiere „PROMPT“, wenn du es ausprobierst"])
        team.ruf = lambda rolle, prompt, *a, **k: (auftraege.append(prompt), {"zeile": next(antw)})[1]
        d_ = team.cta_erzwingen({"zeilen": ["Hook", "A oder B?"]}, "ai-tricks", {"sprache": "de"})
        pruef(d_["zeilen"][-1] == "Kommentiere „PROMPT“, wenn du es ausprobierst" and len(auftraege) == 3 and "HARD RULE" in auftraege[0]
              and "promises something" in auftraege[2] and "'schick'" in auftraege[2],
              "fehlender CTA / Versand-Versprechen -> letzte Zeile neu, mit genau dem Fehler als Auftrag")
        team.ruf = lambda *a, **k: {"zeile": "Welche ist besser, A oder B?"}
        try:
            team.cta_erzwingen({"zeilen": ["Hook", "A oder B?"]}, "ai-tricks", {"sprache": "de"}); fehler = None
        except kritiker_check.HarteSperre as e:
            fehler = e
        pruef(fehler is not None and "4 Umbau-Runden" in str(fehler), "nach 4 Runden ohne CTA -> HarteSperre (Slot auslassen)")
    finally:
        team.ruf = ruf_alt
    log_alt, bauen_alt = gf.log, team.bauen
    try:
        geloggt = []
        gf.log = lambda ereignis, **k: geloggt.append((ereignis, k))
        team.bauen = lambda n, b: (_ for _ in ()).throw(kritiker_check.HarteSperre("kein Keyword-CTA nach 4 Umbau-Runden"))
        gf.produziere("ai-tricks")
        pruef(geloggt and geloggt[-1][0] == "video" and "ausgelassen (harte Sperre" in geloggt[-1][1]["post"],
              "HarteSperre in produziere -> Slot ausgelassen (Exit 0), Grund im Log")
    finally:
        gf.log, team.bauen = log_alt, bauen_alt

    # ------------------------------------------------------------ Vorlagen-Fix Try AI (Ursache erster Wechsel 25,8 s)
    print("\nVorlage Try AI: Hook <= 1,8 s, keine Einstellung > 3,5 s, Keyword-CTA als Schluss")
    import tryai_studio
    run_alt = tryai_studio.subprocess.run
    tryai_studio.subprocess.run = lambda *a, **k: types.SimpleNamespace(returncode=0, stderr="", stdout="")   # kein echtes Rendern
    try:
        quelle = spanisch.parent if spanisch else None
        props_alt = json.loads((quelle / "props.json").read_text(encoding="utf-8")) if quelle else None
        if props_alt:
            vo = TMP / "vorlage-studio"; vo.mkdir()
            shutil.copy(quelle / "voice.mp3", vo / "voice.mp3")
            woerter_ = [(w["s"], w["e"], w["t"]) for w in props_alt["woerter"]]
            plan = {"theme": "creme", "tracker": {"art": "keiner", "labels": []},
                    "szenen": [{k_: v_ for k_, v_ in z.items() if k_ not in ("s", "e")} for z in props_alt["szenen"]] + [{"art": "titel", "zeile1": "x"}]}
            grenzen_ = [0.0, 1.8] + [z["s"] for z in props_alt["szenen"][2:]] + [props_alt["szenen"][-1]["e"], props_alt["dauer"]]
            d_ = {"zeilen": ["l"] * (len(plan["szenen"]) - 1) + ["Kommentiere „PLAN“ und ich schick dir die Vorlage"],
                  "cta": {"frage": "A oder B?", "a": "A", "b": "B"}}
            tryai_studio.render(vo, plan, d_, woerter_, grenzen_, props_alt["dauer"], sprache="de")
            neu_p = json.loads((vo / "props.json").read_text(encoding="utf-8"))
            dauern = [round(z["e"] - z["s"], 2) for z in neu_p["szenen"]]
            print("  TryStudio alt:", [round(z["e"] - z["s"], 1) for z in props_alt["szenen"]], "-> neu:", dauern)
            pruef(neu_p["szenen"][0]["e"] <= 1.8 and max(dauern) <= 3.5, "TryStudio: Hook <= 1,8 s, alle Szenen <= 3,5 s")
            pruef(neu_p["cta"] is None and neu_p["szenen"][-1]["art"] in ("wort", "symbol")
                  and any(z.get("worte") == ["KOMMENTIERE", "PLAN"] for z in neu_p["szenen"]), "Schluss = KOMMENTIERE PLAN statt A/B-Karte")
            pruef(kritiker_check.hook_text(neu_p) != "", "Hook-Text in Frame 0 aus props")
            shutil.rmtree(tryai_studio.STUDIO / "public" / "jobs" / "vorlage-studio", ignore_errors=True)
        # klassische Vorlage (neon_klassik): gleiche Pflicht
        vk = TMP / "vorlage-klassik"; vk.mkdir()
        if quelle:
            shutil.copy(quelle / "voice.mp3", vk / "voice.mp3")
        zeilen_k = ["Sag das niemals zu ChatGPT", "So fragen die meisten und bekommen eine lange langweilige Antwort ohne jeden Nutzen fuer dich",
                    "Mit dem Trick kommt eine klare Liste mit drei Schritten die du sofort umsetzen kannst ohne Umwege",
                    "Der Unterschied ist riesig und du siehst ihn direkt im Vergleich der beiden Antworten nebeneinander",
                    "Kommentiere „PROMPT“ und ich schick dir die Vorlage direkt in deine Nachrichten"]
        woerter_k, t_ = [], 0.0
        for z in zeilen_k:
            for w in z.split():
                woerter_k.append((round(t_, 2), round(t_ + 0.36, 2), w)); t_ += 0.4
        starts_k, idx = [], 0
        for z in zeilen_k:
            starts_k.append(woerter_k[idx][0]); idx += len(z.split())
        starts_k[0], starts_k[1] = 0.0, min(starts_k[1], tryai_studio.HOOK_MAX)
        dauer_k = woerter_k[-1][1] + 1.2
        beats_k = [{"art": "hook"}, {"art": "chat", "seite": "schlecht"}, {"art": "chat", "seite": "gut"}, {"art": "vergleich"}, {"art": "wort", "worte": ["X", "Y"]}]
        k_ = {"hook": ["SAG DAS", "NIEMALS"], "titel": "t", "prompt_schlecht": "a", "prompt_gut": "b", "trick": "c"}
        tryai_tricks.subprocess.run = tryai_studio.subprocess.run
        tryai_tricks.render(vk, k_, "antwort a", "antwort b", {"zeilen": zeilen_k, "cta": {"frage": "A?", "a": "A", "b": "B"}},
                            beats_k, woerter_k, starts_k + [dauer_k], dauer_k, stil={}, sprache="de")
        pk = json.loads((vk / "props.json").read_text(encoding="utf-8"))
        dk = [round(x["e"] - x["s"], 2) for x in pk["beats"]]
        print("  klassisch: Beats", [(x["art"], round(x["e"] - x["s"], 1)) for x in pk["beats"]])
        pruef(pk["beats"][0]["e"] <= 1.8 and max(dk) <= 3.5, "klassisch: Hook <= 1,8 s, alle Beats <= 3,5 s")
        pruef(pk["cta"] is None and any(x.get("worte") == ["KOMMENTIERE", "PROMPT"] for x in pk["beats"]), "klassisch: Schluss = KOMMENTIERE PROMPT")
        shutil.rmtree(tryai_studio.STUDIO / "public" / "jobs" / "vorlage-klassik", ignore_errors=True)
    finally:
        tryai_studio.subprocess.run = run_alt

    # ------------------------------------------------------------ Folgestuecke: 3 Arten im Wechsel (Nico 12.12.)
    print("\nFolgestuecke: Punch-in / Symbol / Stichwort-Karte")
    ww = []
    tt_ = 0.0
    text_ = ("Der Spanisch-Lernplan liefert Tabelle Zielen Vokabeln Uebungen Minuten Wiederholung Grammatik Aussprache Dialoge "
             "Lieder Serien Podcasts Karteikarten Lernzettel Tagesziele Wochenziele Fortschritt Motivation Routine Erfolg "
             "Reisen Urlaub Restaurant Bestellung Smalltalk Plan ") * 2
    for w in text_.split():
        ww.append((round(tt_, 2), round(tt_ + 0.36, 2), w)); tt_ += 0.42
    eintr = [{"art": "titel", "zeile1": "HOOK", "s": 0.0, "e": 1.8}, {"art": "chat", "seite": "vorher", "s": 1.8, "e": 12.0},
             {"art": "terminal", "s": 12.0, "e": 17.0}, {"art": "wort", "worte": ["KOMMENTIERE", "PLAN"], "cta": True, "s": 17.0, "e": tt_ + 1.2}]
    erg = tryai_studio.teilen(eintr, ww)
    arten = [(z["art"], z.get("folge")) for z in erg]
    print("  ", [(round(z["e"] - z["s"], 1), z["art"], z.get("folge") or "-", z.get("icon") or z.get("worte") or "") for z in erg])
    folgen = [z.get("folge") for z in erg if z.get("folge")]
    pruef({"zoom", "symbol", "wort"} <= set(folgen), f"alle 3 Arten kommen vor: {tryai_studio.arten_zaehlen(erg)['folge']}")
    pruef(all(not (a[0] == "wort" and b[0] == "wort") for a, b in zip(arten, arten[1:])), "nie zwei Stichwort-Karten hintereinander")
    pruef(all(not (a.get("zoom") and b.get("zoom")) for a, b in zip(erg, erg[1:])), "nie zwei Punch-ins hintereinander")
    pruef(all(z["basis_s"] == 1.8 and z["basis_e"] == 12.0 for z in erg if z.get("zoom") and z["art"] == "chat"), "Punch-in laeuft auf der Originalzeit weiter (basis_s/basis_e)")
    pruef(all(not (a[1] == "symbol" and b[1] == "symbol") for a, b in zip(arten, arten[1:])), "nie zwei Symbole hintereinander")
    cta_teile = [z for z in erg if z["s"] >= 17.0]
    pruef(all(z.get("worte") == ["KOMMENTIERE", "PLAN"] or (z.get("icon") == "💬" and z.get("wort") == "PLAN") for z in cta_teile)
          and len(cta_teile) >= 2, "CTA-Folgestuecke halten das Keyword (💬 PLAN / KOMMENTIERE PLAN im Wechsel)")
    pruef(not any(z.get("zoom") and z["art"] in tryai_studio.KEIN_ZOOM for z in erg), "kein Punch-in in Textkarten")
    pruef(tryai_studio.symbol_fuer(["den", "Lernplan"]) == ("🗓️", "LERNPLAN") and tryai_studio.symbol_fuer(["und", "dann"]) is None,
          "Symbol aus fester Wortliste, sonst keins")
    pruef(not any("\U0001F1E6" <= ch <= "\U0001F1FF" for v in tryai_studio.SYMBOLE.values() for ch in v), "keine Flaggen-Emojis (Windows rendert sie als Buchstaben)")
    pruef("SICH" not in tryai_studio.stichworte(["sich", "Tabelle", "Ziele"]), "Fuellwoerter keine Stichworte")

    # ------------------------------------------------------------ Bildquellen (Nico 12.12.: Echoes ~2 Min. je Bild)
    print("\nBildquellen: tote Quelle sofort aus, <= 20 s je Bild, Echoes ohne KI-Bilder")
    import bilder, urllib.error, urllib.request as _ur
    alt_b = (_ur.urlopen, bilder.time.sleep, bilder.time.time, bilder._NV_AUS, bilder._POLL_LEER, bilder._GEPRUEFT)
    try:
        aufrufe, uhr = [], [1000.0]
        bilder.time.sleep = lambda s: uhr.__setitem__(0, uhr[0] + s)
        bilder.time.time = lambda: uhr[0]
        def gone(req, timeout=None):
            aufrufe.append(timeout); uhr[0] += 0.3
            raise urllib.error.HTTPError(getattr(req, "full_url", str(req)), 410, "Gone", {}, None)
        _ur.urlopen = gone
        bilder._NV_AUS = False
        pruef(bilder._nvidia("p", TMP / "nv.jpg", "key") is False and len(aufrufe) == 1 and bilder._NV_AUS,
              f"NVIDIA 410 -> 1 Versuch, fuer den Lauf aus (vorher 5 Versuche + 120 s Pausen) ({len(aufrufe)} Aufruf)")
        aufrufe.clear(); bilder._NV_AUS = False; bilder._GEPRUEFT = False
        auto_env = bilder.__dict__.get("env_key")
        import auto as _auto
        env_alt = _auto.env_key
        _auto.env_key = lambda n: "key"
        bilder.quellen_pruefen()
        pruef(bilder._NV_AUS and len(aufrufe) == 1, "Vorabpruefung einmal pro Lauf erkennt totes NVIDIA")
        bilder.quellen_pruefen()
        pruef(len(aufrufe) == 1, "Vorabpruefung laeuft nur einmal")
        _auto.env_key = env_alt
        def haengt(req, timeout=None):
            aufrufe.append(timeout); uhr[0] += timeout   # jede Anfrage schoepft ihren Timeout aus
            raise urllib.error.URLError("timed out")
        aufrufe.clear(); bilder._NV_AUS = False
        start = uhr[0]
        _ur.urlopen = haengt
        bilder._nvidia("p", TMP / "nv.jpg", "key")
        print(f"  NVIDIA haengt: {len(aufrufe)} Aufruf(e), {uhr[0] - start:.0f} s (simuliert)")
        pruef(uhr[0] - start <= bilder.BILD_TIMEOUT + 0.5 and all(t <= bilder.BILD_TIMEOUT for t in aufrufe), "NVIDIA: hoechstens 20 s je Bild")
        def leer(req, timeout=None):
            aufrufe.append(timeout); uhr[0] += 0.3
            raise urllib.error.HTTPError(getattr(req, "full_url", str(req)), 402, "Payment Required", {}, None)
        aufrufe.clear(); bilder._NV_AUS = True; bilder._POLL_LEER = False; bilder._GEPRUEFT = True
        _ur.urlopen = leer
        (TMP / "pl").mkdir(exist_ok=True); (TMP / "pl" / "vorher.jpg").write_bytes(b"x" * 20000)
        try:
            bilder.bilder_laden(["a", "b"], TMP / "pl", 1); fehler = None
        except RuntimeError as e:
            fehler = e
        pruef(len(aufrufe) == 1 and bilder._POLL_LEER, f"Pollinations 402 -> 1 Versuch, danach fuer den Lauf aus ({len(aufrufe)} Aufruf)")
    finally:
        _ur.urlopen, bilder.time.sleep, bilder.time.time, bilder._NV_AUS, bilder._POLL_LEER, bilder._GEPRUEFT = alt_b
    nischen_ = json.loads((GF / "nischen.json").read_text(encoding="utf-8"))
    pruef(team.ki_bilder_erlaubt(nischen_["geschichte"]) is False and team.ki_bilder_erlaubt(nischen_["ai-tricks"]) is True,
          "Echoes: KI-Bilder aus (nur echte Archivbilder), andere Kanaele unveraendert")
    quelle_team = pathlib.Path(team.__file__).read_text(encoding="utf-8")
    import re as _re
    bloecke = [quelle_team[max(0, m.start() - 600):m.start()] for m in _re.finditer(r"bilder\.bilder_laden\(", quelle_team)]
    pruef(len(bloecke) == 2 and all("ki_bilder_erlaubt(cfg)" in b for b in bloecke),
          "jeder KI-Bild-Aufruf in team.py haengt am Schalter ki_bilder")

    # ------------------------------------------------------------ Echoes-Trockenlauf 12.12.: CTA-Versprechen, 0 Fakten, Stempel, Frame 0
    print("\nEchoes-Funde: CTA ohne Versprechen, 0 Fakten, Stempel-Sprache, kein Blitz in Frame 0")
    pruef(not kritiker_check.cta_ok("Comment GEL and I'll send the lab reports.") and kritiker_check.cta_ok("Comment GEL if you would have touched it")
          and kritiker_check.cta_ok("Comment LINK if you agree"), "CTA mit Versand-Versprechen ungueltig, Keyword als Reaktion gueltig")
    import medien, remotion_echoes
    wiki_alt, ruf_alt = medien.wikipedia, team.ruf
    try:
        medien.wikipedia = lambda s: ("Oakville, Washington", "Oakville blobs: in 1994 a gel rained from the sky over Oakville, Washington, a small city. " * 40, "https://x")
        antw_ = iter([{"titel": "Oakville, Washington"}, {"fakten": [], "offen": []}])
        team.ruf = lambda *a, **k: next(antw_)
        try:
            team.recherche("The 1994 Oakville Blobs: gel rained from the sky", "geschichte", {"quelle": "wikipedia"}); fehler = None
        except RuntimeError as e:
            fehler = e
        print("  ->", fehler)
        pruef(fehler is not None and str(fehler).startswith("keine belastbare Quelle") and "0 Fakten" in str(fehler),
              "0 Fakten aus der Quelle -> 'keine belastbare Quelle' (-> Ersatzthema)")
    finally:
        medien.wikipedia, team.ruf = wiki_alt, ruf_alt
    # 12.12.: Trockenlauf brach mit NameError ab (cfg fehlte in pruefen) -> Aufrufstelle selbst testen
    bz = remotion_echoes.pruefen({}, [{"art": "foto", "stempel": "UNGEKLÄRT"}, {"art": "foto", "stempel": "unsolved"}],
                                 {"zeilen": ["Satz eins.", "Satz zwei."]}, "Quelle", None, {"sprache": "en"})
    pruef([b.get("stempel") for b in bz] == ["", "UNSOLVED"], f"pruefen: deutscher Stempel auf englischem Kanal entfernt ({[b.get('stempel') for b in bz]})")
    pruef("UNGEKLÄRT" not in remotion_echoes.stempel_fuer({"sprache": "en"}) and "UNSOLVED" not in remotion_echoes.stempel_fuer({"sprache": "de"}),
          "Stempel nur in der Kanalsprache")
    import random as _rnd
    erste = set()
    for seed in range(40):
        _rnd.seed(seed)
        roh_ = [({"art": "titel"}, None, 0.0, 2.0), ({"art": "wort"}, None, 2.0, 4.0)]
        remotion_echoes.gestalten(roh_, [])
        erste.add(roh_[0][0]["trans"])
    pruef(not erste & {"flash", "glitch"}, f"erster Beat nie mit Blitz/Glitch (Frame 0 lesbar): {sorted(erste)}")

    cs = remotion_echoes.cta_schluss({"art": "wort", "cta": True, "worte": ["COMMENT", "ORIGINS"]}, 27.99, 32.61)
    print("  CTA-Schluss Echoes:", [(round(e_ - s_, 2), b_["worte"]) for b_, _, s_, e_ in cs])
    pruef(len(cs) == 2 and cs[0][0]["worte"] == ["COMMENT", "ORIGINS"] and cs[1][0]["worte"] == ["ORIGINS"]
          and all(e_ - s_ <= 3.0 for _, _, s_, e_ in cs) and cs[-1][3] == 32.61, "Echoes-Schluss: nur das Keyword bis zum Ende, Stuecke <= 3 s")

    # ------------------------------------------------------------ Review-Funde 12.12.
    print("\nReview-Funde: Tageslimit vor dem Bauen, A/B als CTA, Laenge nach der Stimme, Aehnlichkeit = harte Sperre")
    heute_ = gf.HEUTE
    POSTED.write_text(json.dumps({f"out/geschichte/x{i}": {"konto": "neu", "zeit": f"{heute_}T0{i}:00"} for i in range(3)}), encoding="utf-8")
    pruef(gf.tageslimit_erreicht("geschichte") is True and gf.tageslimit_erreicht("ai-tricks") is False, "Tageslimit: 3/3 Echoes erreicht, Try AI frei")
    log_alt, bauen_alt, posten_alt = gf.log, team.bauen, os.environ.get("GF_POSTEN")
    try:
        geloggt, gebaut = [], []
        gf.log = lambda ereignis, **k: geloggt.append((ereignis, k))
        team.bauen = lambda n, b: gebaut.append(n) or (_ for _ in ()).throw(AssertionError("darf nicht bauen"))
        os.environ["GF_POSTEN"] = "1"
        gf.produziere("geschichte")
        pruef(not gebaut and geloggt[-1][1].get("post", "").startswith("ausgelassen (Tageslimit"), "Tageslimit erreicht -> gar nicht erst gebaut, im Log")
    finally:
        gf.log, team.bauen = log_alt, bauen_alt
        os.environ["GF_POSTEN"] = posten_alt if posten_alt is not None else "1"
        POSTED.write_bytes(SICHERUNG)
    pruef(kritiker_check.cta_wort("Comment GEL or STONE") is None and kritiker_check.cta_wort("Kommentiere „KI“ oder „MENSCH“") is None
          and kritiker_check.cta_wort("Comment GEL if you would have touched it") == "GEL", "'GEL or STONE' ist Abstimmung, kein Keyword-CTA")
    try:
        kritiker_check.laenge_pruefen(52.0, {"laenge": [20, 45]}); fehler = None
    except kritiker_check.HarteSperre as e:
        fehler = e
    pruef(fehler is not None and "52.0 s" in str(fehler), "Laenge ausserhalb -> HarteSperre schon nach der Stimme")
    kritiker_check.laenge_pruefen(33.0, {"laenge": [20, 45]})
    for pfad_ in ("team.py", "tryai_tricks.py"):
        q_ = (GF / pfad_).read_text(encoding="utf-8")
        pruef("RuntimeError(f\"Harte Sperre vor dem Rendern" not in q_ and "HarteSperre(f\"vor dem Rendern" in q_ and "laenge_pruefen(dauer, cfg)" in q_,
              f"{pfad_}: Aehnlichkeits-Sperre = HarteSperre, Laengenpruefung nach der Stimme")
    wf_ = (GF.parent / ".github/workflows/geschaeftsfuehrer.yml").read_text(encoding="utf-8")
    pruef("video_kritik.json" not in wf_ and "team.json" not in wf_, "keine Kritiker-Texte in Actions-Artefakten")

    # ------------------------------------------------------------ Repo-Groesse im Sonntagsbericht
    print("\nRepo-Groesse (Sonntagsbericht)")
    import subprocess as _sp2
    run_alt = _sp2.run
    try:
        _sp2.run = lambda *a, **k: types.SimpleNamespace(stdout="count: 1\nsize: 1024\nsize-pack: 520000\n")
        t = gf.repo_groesse(); print(" ", t)
        pruef("508.8 MB" in t and "auslagern" in t, "ab 500 MB: Vorschlag Archiv auslagern")
        _sp2.run = lambda *a, **k: types.SimpleNamespace(stdout="count: 1\nsize: 6451\nsize-pack: 0\n")
        t = gf.repo_groesse(); print(" ", t)
        pruef("6.3 MB" in t and "auslagern" not in t, "unter 500 MB: nur Groesse")
    finally:
        _sp2.run = run_alt
    pruef("Repo-Groesse" in gf.ueberwachung("2026-12-13", pushen=False)[0]
          and "Repo-Groesse" not in gf.ueberwachung("2026-12-12", pushen=False)[0], "nur im Sonntagsbericht")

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
    pruef("Terminquote offen" in text and [a[0] for a in alarme] == ["S1: Kritiker-Inflation?"],
          "ohne Terminbelege nur Inflationsalarm")
    daten = []
    for i, (uhr, kanal) in enumerate(termine.PLAN):
        zeit = datetime.datetime.fromisoformat(f"{h}T{uhr}").replace(tzinfo=termine.BERLIN)
        daten.append(dict(ereignis="video", nische=kanal, note=9, post="gepostet" if i in (0, 4) else "gesperrt",
                          **termine.dispatch(kanal, zeit.isoformat(), str(i+1), 1)))
    tag(h, daten)
    text, alarme = gf.ueberwachung(h.isoformat(), pushen=False)
    pruef([a[0] for a in alarme] == ["S1: mehr als 50 % Slots ausgelassen", "S1: Kritiker-Inflation?"], f"Alarme: {[a[0] for a in alarme]}")
    print(f"\nALLE {ok_zahl} PRUEFUNGEN BESTANDEN")
finally:
    POSTED.write_bytes(SICHERUNG)
    print(f"posted.json zurueck: sha256 {hashlib.sha256(POSTED.read_bytes()).hexdigest()[:12]} "
          f"({'identisch' if hashlib.sha256(POSTED.read_bytes()).hexdigest() == HASH else 'ABWEICHEND!'})")
    shutil.rmtree(gf.ROOT / "out" / "_s1test", ignore_errors=True)
    shutil.rmtree(TMP, ignore_errors=True)
