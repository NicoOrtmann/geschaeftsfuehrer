"""S3: Look-/Cover-/Musik-Auswahl mit festen Testdaten, Neustart, leerer Historie; Keyword-CTA; Ehrlichkeit; Lautheit.
    py -B tests/test_s3_looks.py
"""
import json, os, pathlib, random, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gf"))
os.environ.setdefault("GF_POSTEN", "0")
import looks, serie  # noqa: E402

KANAELE = {"ai-tricks": "try", "geschichte": "echoes"}


def simuliere(nische, n, seed=7, start=None, hooks=None):
    """n Videos nacheinander waehlen, jedes als posted.json-Eintrag ins Gedaechtnis -> Liste der Wahlen."""
    rng = random.Random(seed)
    posted = dict(start or {})
    wahlen = []
    for i in range(n):
        frueher = serie.gedaechtnis(KANAELE[nische], posted=posted)
        hook = (hooks or ["Warum 3 Prompts besser sind?", "Niemand prüft das", "Das passierte 1917"])[i % 3]
        w = looks.waehlen(nische, frueher, hook, rng)
        wahlen.append(w)
        posted[f"v{len(posted):03d}"] = {"konto": KANAELE[nische], "zeit": f"2026-12-{14 + i // 4:02d}T{8 + i % 4:02d}:00",
                                         "hook": hook, "thema": f"t{i}", "look": w["look"], "cover": w["cover"], "musik": w["musik"]}
    return wahlen, posted


class Registry(unittest.TestCase):
    def test_je_kanal_drei_looks_fuenf_cover_eigene_kompositionen(self):
        r = looks.registry()["kanaele"]
        komp = set()
        for n in KANAELE:
            self.assertEqual(len(r[n]["looks"]), 3, n)
            self.assertEqual(len(r[n]["cover"]), 5, n)
            komp |= {x["komposition"] for x in r[n]["looks"].values()}
        self.assertEqual(len(komp), 6)
        # Remotion selbst fragen, welche Kompositionen es gibt (60 fps)
        npx = shutil.which("npx.cmd") or shutil.which("npx") or "npx"
        out = subprocess.run([npx, "remotion", "compositions", "src/index.ts"], cwd=ROOT / "studio", capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
        for k in komp:
            zeile = next((z for z in out.splitlines() if z.split()[:1] == [k]), "")
            self.assertTrue(zeile, f"Komposition {k} fehlt in Remotion")
            self.assertEqual(zeile.split()[1], "60", zeile)

    def test_musik_pool_mind_8_belegbar_je_kanal(self):
        for n in KANAELE:
            ok, luecken = looks.pool(n)
            self.assertGreaterEqual(len(ok), 8, f"{n}: nur {len(ok)} nutzbare Stuecke, Luecken {luecken}")
            self.assertTrue(all(m["lizenz"] == "eigen" and m["herkunft"] for m in ok))

    def test_pool_meldet_luecken(self):
        alt = looks.POOL
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "pool.json"
            p.write_text(json.dumps({"ai-tricks": [{"datei": "musik_s3/gibtsnicht.mp3", "lizenz": "eigen", "herkunft": "x"},
                                                   {"datei": "musik_el/tryai_0.mp3", "lizenz": "unbekannt", "herkunft": "ElevenLabs"},
                                                   {"datei": "musik_s3/tryai_0_lofi_kreide.mp3", "lizenz": "eigen", "herkunft": ""}]}), encoding="utf-8")
            looks.POOL = p
            try:
                ok, luecken = looks.pool("ai-tricks")
            finally:
                looks.POOL = alt
        self.assertEqual(ok, [])
        self.assertEqual([g.split()[0] for _, g in luecken], ["Datei", "Lizenz", "Herkunft"])


class Rotation(unittest.TestCase):
    def test_leere_historie(self):
        for n in KANAELE:
            w = looks.waehlen(n, [], "Warum?", random.Random(1))
            self.assertIn(w["look"], looks.registry()["kanaele"][n]["looks"])
            self.assertTrue(w["musik"])

    def test_zwoelf_videos_regeln(self):
        for n in KANAELE:
            for seed in range(5):
                wahlen, _ = simuliere(n, 12, seed)
                lk = [w["look"] for w in wahlen]
                self.assertTrue(all(a != b for a, b in zip(lk, lk[1:])), f"{n} Look doppelt: {lk}")
                for i in range(len(lk) - 2):
                    self.assertEqual(len(set(lk[i:i + 3])), 3, f"{n}: Fenster {i} hat nicht alle 3 Looks: {lk}")
                cv = [w["cover"] for w in wahlen]
                for i in range(2, len(cv)):
                    self.assertNotIn(cv[i], cv[i - 2:i], f"{n}: Cover {cv[i]} aus den letzten 2: {cv}")
                mu = [w["musik"] for w in wahlen]
                for i in range(4, len(mu)):
                    self.assertNotIn(mu[i], mu[i - 4:i], f"{n}: Musik wiederholt: {mu}")

    def test_vier_videos_alle_drei_looks(self):
        for n in KANAELE:
            for seed in range(10):
                wahlen, _ = simuliere(n, 4, seed)
                self.assertEqual(len({w["look"] for w in wahlen}), 3)

    def test_neustart_gleiches_ergebnis(self):
        """Gedaechtnis kommt aus posted.json: nach 'Neustart' (Datei neu gelesen) dieselbe Sperrlage."""
        for n in KANAELE:
            _, posted = simuliere(n, 5, 3)
            with tempfile.TemporaryDirectory() as d:
                p = pathlib.Path(d) / "posted.json"
                p.write_text(json.dumps(posted), encoding="utf-8")
                neu = json.loads(p.read_text(encoding="utf-8"))
            vorher = serie.gedaechtnis(KANAELE[n], posted=posted)
            nachher = serie.gedaechtnis(KANAELE[n], posted=neu)
            self.assertEqual(vorher, nachher)
            a = looks.waehlen(n, vorher, "x", random.Random(99))
            b = looks.waehlen(n, nachher, "x", random.Random(99))
            self.assertEqual(a, b)
            self.assertNotEqual(a["look"], vorher[-1]["look"])

    def test_altbestand_ohne_s3_felder(self):
        """S2-Eintraege tragen theme 'creme' im stil statt look: sperren nichts, Wahl laeuft."""
        alt = {f"a{i}": {"konto": "try", "zeit": f"2026-12-1{i}T10:00", "hook": "h", "stil": {"theme": "creme"}} for i in range(3)}
        frueher = serie.gedaechtnis("try", posted=alt)
        w = looks.waehlen("ai-tricks", frueher, "h", random.Random(1))
        self.assertIn(w["look"], ("papier", "neon", "bloecke"))

    def test_cover_passt_zum_hook(self):
        rng = random.Random(4)
        for _ in range(30):
            c = looks.cover_waehlen("ai-tricks", [], "Niemand prüft das", rng)
            self.assertNotIn(c, ("zahl", "frage"))
        self.assertIn(looks.cover_waehlen("ai-tricks", [{"cover": "split"}, {"cover": "prompt"}, {"cover": "sticker"}], "3 Tricks?", rng),
                      ("zahl", "frage"))


class CtaUndEhrlichkeit(unittest.TestCase):
    def test_cta_wort(self):
        self.assertIsNone(looks.cta_wort_check("PROMPT", []))
        self.assertIn("letzten 2", looks.cta_wort_check("PROMPT", [{"cta_wort": "LISTE"}, {"cta_wort": "prompt"}]))
        self.assertIsNone(looks.cta_wort_check("PROMPT", [{"cta_wort": "PROMPT"}, {"cta_wort": "A"}, {"cta_wort": "B"}]))
        self.assertIn("3-14", looks.cta_wort_check("", []))

    def test_skript_ehrlich(self):
        a = "Ein Rezept: Mehl, Zucker, Eier und Butter mischen, 25 Minuten backen."
        b = "1. Mehl sieben 2. Zucker und Butter schaumig 3. Eier einzeln 4. 180 Grad, 25 Minuten"
        ok = ["Normal fragst du so.", "Die Antwort nennt 25 Minuten.", "Kommentiere „BACKEN“"]
        self.assertEqual(looks.skript_ehrlich(ok, a, b), [])
        falsch = ["Die normale Antwort sagt „nur Zucker“.", "Die Antwort sagt 90 Minuten.", "Kommentiere „BACKEN“"]
        bef = looks.skript_ehrlich(falsch, a, b)
        self.assertEqual(len(bef), 2, bef)

    def test_review_keine_falschen_sperren(self):
        """Review 67748d0: Apostroph ist kein Zitat, beilaeufige Zahlen ('in 30 Sekunden') sperren nicht."""
        a, b = "Hier ist ein Plan mit vielen Zeilen.", "| Woche | Thema |"
        zeilen = ["It's wild: ChatGPT didn't say what you'd expect", "Ich hab das in 30 Sekunden gefragt", "Comment PROMPT"]
        self.assertEqual(looks.skript_ehrlich(zeilen, a, b), [])
        # Zahl in einer Aussage ueber die Antwort wird weiter geprueft
        self.assertEqual(len(looks.skript_ehrlich(["Die Antwort nennt 12 Wochen.", "Kommentiere „PLAN“"], a, b)), 1)

    def test_nur_aussage_gegen_volle_antwort(self):
        """Video-QC-Fall: 'nur „Zucker“' obwohl die Antwort mehr enthaelt -> Befund; stimmt die Nur-Aussage, kein Befund."""
        a = "Zucker, Mehl, Eier, Butter und eine Prise Salz verruehren und 25 Minuten backen."
        self.assertEqual(len(looks.skript_ehrlich(["Normal sagt sie nur „Zucker“.", "Kommentiere „BACKEN“"], a, "x")), 1)
        self.assertEqual(looks.skript_ehrlich(["Normal sagt sie nur „Zucker“.", "Kommentiere „BACKEN“"], "Zucker.", "x"), [])

    def test_rereview_fehlalarme_und_zuordnung(self):
        lang = "Rolle: Du bist Lehrer. Erklaere Schritt fuer Schritt mit Beispielen und Uebungen fuer jede Woche."
        self.assertEqual(looks.skript_ehrlich(["Es gibt 100 Prozent mehr Reichweite", "Kommentiere „ABC“"], "x", "y"), [])
        self.assertEqual(looks.skript_ehrlich(["Die KI sagt, in 2024 wird alles anders", "Kommentiere „ABC“"], "x", "y"), [])
        self.assertEqual(looks.skript_ehrlich(['Nur 1 Trick: "Rolle"', "Kommentiere „ABC“"], lang, lang), [])
        # Zuordnung: 'Normal liefert nur "Zucker"' prueft die normale Antwort, auch wenn die Trick-Antwort kurz ist
        a = "Zucker, Mehl, Eier, Butter und eine Prise Salz, dann 25 Minuten backen."
        self.assertEqual(len(looks.skript_ehrlich(['Normal liefert nur "Zucker"', "Kommentiere „ABC“"], a, "Zucker")), 1)

    def test_cta_laenge_eigener_grund(self):
        self.assertIn("(Laenge)", looks.cta_wort_check("AB", []))

    def test_echoes_frage_nur_mit_fragezeichen(self):
        rng = random.Random(2)
        for _ in range(30):
            self.assertNotEqual(looks.cover_waehlen("geschichte", [], "The file was never closed.", rng), "frage")

    def test_musik_beschaedigt_gilt_als_luecke(self):
        ok, _ = looks.pool("ai-tricks")
        m = dict(ok[0], bytes=10 ** 9)   # Datei viel kleiner als belegt -> abgeschnitten
        self.assertFalse(looks._datei_ok(m))
        self.assertTrue(looks._datei_ok(ok[0]))

    def test_musik_manifest_bleibt_bei_sicherstellen(self):
        """Re-Review 3: main(schreiben=False) darf das versionierte Manifest nicht umschreiben."""
        import musik_pool
        alt = musik_pool.MANIFEST
        with tempfile.TemporaryDirectory() as d:
            ziel = pathlib.Path(d) / "man.json"
            ziel.write_text("UNVERAENDERT", encoding="utf-8")
            musik_pool.MANIFEST = ziel
            try:
                musik_pool.main(schreiben=False)
                self.assertEqual(ziel.read_text(encoding="utf-8"), "UNVERAENDERT")
                musik_pool.main(schreiben=True)
                self.assertNotEqual(ziel.read_text(encoding="utf-8"), "UNVERAENDERT")
            finally:
                musik_pool.MANIFEST = alt

    def test_klang_signatur_je_look(self):
        """Jeder Look klingt anders: Tauschtabelle zeigt auf vorhandene Dateien, ohne Look bleibt der Standard."""
        self.assertEqual(looks.ton_pfad("whoosh", "sfx_el/tryai/"), "sfx_el/tryai/whoosh.mp3")
        pfade = {l: looks.ton_pfad("whoosh", "sfx_el/tryai/", l, "ai-tricks") for l in ("papier", "neon", "bloecke")}
        self.assertEqual(len(set(pfade.values())), 3, pfade)
        pfade = {l: looks.ton_pfad("whoosh", "sfx_el/echoes/", l, "geschichte") for l in ("akte", "karte", "zaehler")}
        self.assertEqual(len(set(pfade.values())), 3, pfade)
        for n, k in looks.registry()["kanaele"].items():
            ordner = "sfx_el/tryai/" if n == "ai-tricks" else "sfx_el/echoes/"
            for look, cfg in k["looks"].items():
                for alt, neu in cfg["sfx_tausch"].items():
                    self.assertTrue(looks.ton_pfad(alt, ordner, look, n), (look, alt, neu))
        self.assertIsNone(looks.ton_pfad("gibtsnicht", "sfx_el/tryai/", "neon", "ai-tricks"))
        self.assertEqual(looks.ton_pfad("whoosh", "sfx_el/tryai/", "neon", "unbekannt"), "sfx_el/tryai/whoosh.mp3")

    def test_texte_sprache(self):
        self.assertEqual(looks.texte("de")["vorher"], "VORHER")
        self.assertEqual(looks.texte("en")["kommentiere"], "COMMENT")


class Lautheit(unittest.TestCase):
    def test_stumm_wird_uebersprungen(self):
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "stumm.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=108x192:d=2", "-f", "lavfi",
                            "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", "-shortest", "-c:v", "libx264", "-c:a", "aac", str(v)], check=True)
            self.assertEqual(looks.lautheit_normalisieren(v), (None, None, None))

    def test_normalisieren_auf_minus_14(self):
        quelle = next((ROOT.parent / "gf-s2c-wt" / "gf" / "out").rglob("video.mp4"), None)
        if not quelle:
            self.skipTest("kein Referenzvideo")
        with tempfile.TemporaryDirectory() as d:
            v = pathlib.Path(d) / "video.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(quelle), "-t", "8", "-c", "copy", str(v)], check=True)
            vor, nach, tp = looks.lautheit_normalisieren(v)
            self.assertLessEqual(abs(nach - looks.LUFS_ZIEL), 1.0, (vor, nach))
            self.assertLessEqual(tp, -1.0)
            # Bildspur unveraendert kopiert
            p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(v)],
                               capture_output=True, text=True)
            self.assertEqual(p.stdout.strip().strip(",").split(",")[:2], ["1080", "1920"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
