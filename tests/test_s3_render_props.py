"""S3-Integration ohne Vollrender: tryai_studio.render und remotion_echoes.render bauen mit Look-Wahl die echten Props;
der Remotion-Aufruf wird abgefangen (kein Video), die Lautheit ist gestubbt. Die Props liegen danach unter
_tmp/s3_props/ und koennen als Standbild gerendert werden.
    py -B tests/test_s3_render_props.py
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, types, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gf"))
os.environ.setdefault("GF_POSTEN", "0")
import looks, remotion_echoes, tryai_studio  # noqa: E402

AUSGABE = ROOT / "_tmp" / "s3_props"
STIMME = ROOT / "studio" / "public" / "musik_s3" / "tryai_0_lofi_kreide.mp3"   # irgendeine vorhandene MP3 als Stimmen-Ersatz


def woerter_aus(zeilen, takt=0.32):
    w, t = [], 0.0
    for z in zeilen:
        for x in z.split():
            w.append((round(t, 3), round(t + takt * 0.9, 3), x)); t += takt
        t += 0.25
    return w


def grenzen_aus(zeilen, woerter, dauer, hook_max=1.6):
    starts, idx = [], 0
    for z in zeilen:
        starts.append(woerter[min(idx, len(woerter) - 1)][0]); idx += len(z.split())
    starts[0] = 0.0
    starts[1] = min(starts[1], hook_max)
    return starts + [dauer]


class Abfang:
    def __init__(self):
        self.cmd = None

    def __call__(self, cmd, **kw):
        self.cmd = cmd
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")


class RenderProps(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.alt_run, self.alt_norm = subprocess.run, looks.lautheit_normalisieren
        looks.lautheit_normalisieren = lambda v: (-20.0, -14.0, -1.6)
        AUSGABE.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        tryai_studio.subprocess.run = self.alt_run
        remotion_echoes.subprocess.run = self.alt_run
        looks.lautheit_normalisieren = self.alt_norm
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_try_props(self):
        zeilen = ["Nie wieder Textwüsten mit diesem Zusatz", "Normal fragst du nach einem Lernplan.", "Die Antwort ist eine lange Textwand.",
                  "Mit dem Zusatz kommt eine Tabelle.", "Kommentiere „TABELLE“, wenn du es testest."]
        woerter = woerter_aus(zeilen)
        dauer = woerter[-1][1] + 1.2
        grenzen = grenzen_aus(zeilen, woerter, dauer)
        a = "Hier ist ein Lernplan. " * 12
        b = "| Woche | Thema |\n| 1 | Aussprache |\n| 2 | Verben |" * 4
        plan = {"theme": "creme", "tracker": {"art": "keiner"}, "szenen": [
            {"art": "titel", "zeile1": "NIE WIEDER TEXTWÜSTEN", "tag": "HOOK"},
            {"art": "chat", "seite": "vorher", "prompt": "Mach mir einen Lernplan", "antwort": a, "tag": "NORMAL"},
            {"art": "vorher_nachher", "vorher": a, "nachher": b, "tag": "VERGLEICH"},
            {"art": "balken", "a_wert": len(b), "b_wert": len(a), "tag": "ZEICHEN"},
            {"art": "titel", "zeile1": "TABELLE", "tag": "CTA"}]}
        ordner = self.tmp / "2026-12-13_s3-try-probe"
        ordner.mkdir()
        shutil.copy(STIMME, ordner / "voice.mp3")
        wahl = {"look": "bloecke", "komposition": "TryBloecke", "cover": "split", "musik": "musik_s3/tryai_3_pluck_pop.mp3"}
        fang = Abfang()
        tryai_studio.subprocess.run = fang
        tryai_studio.render(ordner, plan, {"zeilen": zeilen}, woerter, grenzen, dauer, sprache="de", wahl=wahl)
        self.assertEqual(fang.cmd[4], "TryBloecke")
        p = json.loads((ordner / "props.json").read_text(encoding="utf-8"))
        self.assertEqual(p["look"], "bloecke")
        self.assertEqual(p["musik"], wahl["musik"])
        self.assertEqual(p["cover"], {"layout": "split", "e": grenzen[1], "hook": zeilen[0]})
        self.assertLessEqual(p["cover"]["e"], 2.0)
        self.assertEqual(p["kw"]["wort"], "TABELLE")
        self.assertEqual(p["kw"]["label"], "KOMMENTIERE")
        self.assertAlmostEqual(p["kw"]["s"], grenzen[-2], places=3)
        vn = next(z for z in p["szenen"] if z["art"] == "vorher_nachher")
        self.assertEqual((vn["label_v"], vn["label_n"]), ("VORHER", "NACHHER"))
        bal = next(z for z in p["szenen"] if z["art"] == "balken")
        self.assertEqual((bal["a_label"], bal["b_label"]), ("Mit Trick", "Normal"))
        # Ohne Look: alter Weg unveraendert
        fang2 = Abfang()
        tryai_studio.subprocess.run = fang2
        tryai_studio.render(ordner, plan, {"zeilen": zeilen}, woerter, grenzen, dauer, sprache="de")
        self.assertEqual(fang2.cmd[4], "TryStudio")
        self.assertNotIn("look", json.loads((ordner / "props.json").read_text(encoding="utf-8")))
        # fuer die Standbild-Probe: mit Look erneut erzeugen und sichern
        tryai_studio.subprocess.run = Abfang()
        tryai_studio.render(ordner, plan, {"zeilen": zeilen}, woerter, grenzen, dauer, sprache="de", wahl=wahl)
        self._sichern(ordner, "try_bloecke")

    def test_echoes_props(self):
        zeilen = ["In 1917, a ship blast flattened a whole city district.", "Two ships collided in Halifax harbour.",
                  "One carried explosives for the war.", "The blast killed about 2,000 people.", "Comment HALIFAX if you never heard of it."]
        woerter = [{"s": s, "e": e, "t": t} for s, e, t in woerter_aus(zeilen)]
        dauer = woerter[-1]["e"] + 1.0
        grenzen = grenzen_aus(zeilen, [(w["s"], w["e"], w["t"]) for w in woerter], dauer, 2.0)
        meta = {"r": {"hook": "Halifax", "ort": "Halifax, Canada", "jahr": 1917, "fall": "Halifax Explosion",
                      "cta": {"frage": "A or B?", "a": "x", "b": "y"}},
                "koord": (44.65, -63.57), "echt": set(), "woerter": woerter, "saetze": zeilen, "sprache": "en",
                "roh": [{"art": "titel", "titel": "HALIFAX 1917"}, {"art": "karte"}, {"art": "zahl", "zahl": "2,000", "zahlKlein": "DEAD"},
                        {"art": "wort", "worte": ["ONE", "BLAST"]}, {"art": "cta"}]}
        schnitte = [(None, grenzen[i], grenzen[i + 1]) for i in range(len(zeilen))]
        ordner = self.tmp / "2026-12-13_s3-echo-probe"
        ordner.mkdir()
        shutil.copy(STIMME, ordner / "voice.mp3")
        wahl = {"look": "karte", "komposition": "EchoKarte", "cover": "karte", "musik": "musik_s3/echoes_6_reise_puls.mp3"}
        fang = Abfang()
        remotion_echoes.subprocess.run = fang
        remotion_echoes.render(ordner, meta, schnitte, dauer, None, wahl=wahl, zeilen=zeilen, grenzen=grenzen)
        self.assertEqual(fang.cmd[4], "EchoKarte")
        p = json.loads((ordner / "props.json").read_text(encoding="utf-8"))
        self.assertEqual(p["look"], "karte")
        self.assertEqual(p["cover"]["hook"], zeilen[0])
        self.assertLessEqual(p["cover"]["e"], 2.0)
        self.assertEqual(p["kw"]["wort"], "HALIFAX")
        self.assertEqual(p["kw"]["label"], "COMMENT")
        self.assertIsNone(p["cta"], "A/B-Karte muss bei Keyword-CTA entfallen")
        self.assertEqual(p["musik"], wahl["musik"])
        self._sichern(ordner, "echo_karte", job_neu=True)

    def _sichern(self, ordner, name, job_neu=False):
        """Props + Job-Dateien fuer die Standbild-Probe dauerhaft ablegen (remotion_echoes loescht seinen Job-Ordner)."""
        p = json.loads((ordner / "props.json").read_text(encoding="utf-8"))
        job = ROOT / "studio" / "public" / "jobs" / f"s3probe-{name}"
        job.mkdir(parents=True, exist_ok=True)
        shutil.copy(ordner / "voice.mp3", job / "voice.mp3")
        p["audio"] = f"jobs/s3probe-{name}/voice.mp3"
        (AUSGABE / f"{name}.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    unittest.main(verbosity=1)
