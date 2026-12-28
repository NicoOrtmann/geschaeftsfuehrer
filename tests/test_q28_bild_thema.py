"""Gesehene Defekte an lokalen Videos vom 22. bis 26.12.: fremdes Porträt über der Tatfrage, erfundene Quellen, leeres Titelbild."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, gehirn, kritiker_check, medien, remotion_echoes, serie, team


def bild(titel, i=0):
    return dict(url=f"u{titel}{i}", sha1=f"{titel}{i}", titel=f"File:{titel}.jpg", beschreibung="", jahr=1912, lizenz="Public domain", art="frei")


class Personen(unittest.TestCase):
    TEXT = "Eldham Hall fire. How did one man burn forty rooms?"

    def test_nur_portraets_ohne_nennung(self):
        for titel, text, fremd in [
                ("Peter Example Portrait (cropped)", self.TEXT, True), ("Headshot of Peter Example", self.TEXT, True),
                ("Peter Example Portrait (cropped)", self.TEXT + " Peter Example held the keys.", False),
                ("Portrait of Eldham Hall", self.TEXT, False), ("Ruins after the blaze", self.TEXT, False),
                ("Firemen with ladder", self.TEXT, False), ("Firefighters searching wreckage (cropped)", self.TEXT, False)]:
            with self.subTest(titel=titel, text=text[-20:]):
                self.assertIs(team.fremde_person(bild(titel), text), fremd)
        self.assertFalse(team.fremde_person({"url": "x"}, self.TEXT))

    def regie(self, pool):
        geladen = []
        ordner = Path(self.enterContext(tempfile.TemporaryDirectory()))

        def laden(url, ziel):
            geladen.append(url)
            ziel.write_bytes(url.encode())
            return True
        d = {"zeilen": ["How did one man burn forty rooms?", "Nobody saw the keys.", "Comment KEYS if you know"]}
        with patch.multiple(team, QUELL_TITEL="Eldham Hall fire", THEMEN_POOL=pool, EREIGNIS_JAHR=[1912], BILDJAHRE=[], NACHWEISE=[],
                            ruf=lambda rolle, *a, **k: {"plan": [], "wahl": []}), \
                patch.multiple(medien, laden=laden, commons=lambda *a: []), patch.object(remotion_echoes, "brauchbar", return_value=True):
            plan, echt, _ = team.bildregie(d, "geschichte", auto.NICHEN["geschichte"], ordner)
        return geladen, echt

    def test_ereignisbild_zuerst_und_kein_fremdes_gesicht(self):
        pool = [bild("Peter Example Portrait (cropped)"), bild("Crowd in the street"), bild("Eldham Hall fire ruins"),
                *(bild("Ladder", i) for i in range(5))]
        fremd, ereignis = pool[0]["url"], pool[2]["url"]
        geladen, echt = self.regie(pool)
        self.assertEqual(geladen[0], ereignis)   # wird Titelbild hinter dem Einstieg
        self.assertNotIn(fremd, geladen)
        self.assertEqual(echt, 7)


class Vorgaben(unittest.TestCase):
    def test_try_ai_bekommt_keinen_quellen_einstieg_zugewiesen(self):
        for letzte in ([], ["pov"], ["pov", "zahl", "ergebnis"], ["ergebnis", "geheimnis", "frage"]):
            verlauf = [dict(mechanismus=m, familie=None, domaene=None) for m in letzte]
            with self.subTest(letzte=letzte), patch.object(team, "HOOK_PLAN", [None, []]), \
                    patch.object(serie, "gedaechtnis", return_value=verlauf):
                team.gedaechtnis_laden("ai-tricks")
                self.assertEqual(team.HOOK_PLAN[0][-1], "beleg")   # erlaubt bleibt er, Wörter wie Brief sperren nicht
                self.assertNotIn("beleg", team.HOOK_PLAN[1])

    def experiment(self, text, gesperrt):
        cfg = {"experiment": text}
        with patch.object(team, "HOOK_PLAN", [["frage"], gesperrt]):
            team.einstieg_planen(cfg)
        return cfg["experiment"]

    def test_gesperrte_zahl_nicht_weiter_verlangen(self):
        # Wortlaut der Tagespläne vom 25., 26. und 28.12.
        for text in ("Hook‑Struktur ändern: Immer mit einer genauen Opfer‑/Objekt‑Zahl innerhalb der ersten drei Worte beginnen",
                     "Hook‑Struktur: Beginn mit exakter Opferzahl in den ersten drei Worten", "Open the hook with an exact number",
                     "Start the hook with numbers", "Open the hook by counting the victims"):
            with self.subTest(text=text):
                self.assertEqual(self.experiment(text, ["zahl"]), "")
                self.assertEqual(self.experiment(text, []), text)
        for text in ("Hook‑Typ von Zahlen‑Hook zu Paradox‑Hook ändern – sonst gleiche Struktur.",
                     "Hook‑Typ von \"count‑trauma\" zu \"impossible paradox\" ändern", "Video-Länge auf exakt 27 Sekunden reduzieren",
                     "Anzahl der Schnitte verdoppeln", "Make the hook speak to our account audience"):
            with self.subTest(text=text):
                self.assertEqual(self.experiment(text, ["zahl"]), text)

    def test_keine_gewalt_an_schulen(self):
        for name, weg in [("Example Elementary School shooting: x y", True), ("Example High School massacre: x", True),
                          ("2001 Example College murders: x", True),
                          ("Massacre at Example University: x", True), ("Mary Celeste: Ten sailors left a ship.", False),
                          ("Example School fire of 1908: The doors opened inwards.", False), ("Boston Massacre: Five died.", False)]:
            with self.subTest(name=name):
                self.assertIs(gehirn.schulgewalt(name), weg)
        with tempfile.TemporaryDirectory() as tmp, patch.object(gehirn, "THEMEN", Path(tmp) / "t.json"), \
                patch.object(gehirn, "system_prompt", return_value=""):
            gut = ["Mary Celeste: Ten sailors left a ship.", "Hall fire: It burned.", "Halifax Explosion: A ship exploded."]
            gehirn.THEMEN.write_text(json.dumps({"geschichte": {"offen": ["Example School shooting: x", *gut], "erledigt": []}}))
            self.assertEqual(gehirn.naechstes_thema("geschichte", auto.NICHEN["geschichte"], None), gut[0])
            self.assertIn("Example School shooting: x", json.loads(gehirn.THEMEN.read_text())["geschichte"]["erledigt"])


class Titelbild(unittest.TestCase):
    def test_leeres_erstes_bild_sperrt_im_fertigen_video(self):
        ordner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        voll = "drawbox=w=60:h=320:c=white:t=fill"
        for name, filter_, leer in [("schwarz", voll + ":enable='gt(t,0.4)'", True), ("text", voll, False)]:
            video = ordner / (name + ".mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=black:size=180x320:rate=10", "-t", "3",
                            "-vf", filter_, str(video)], check=True)
            m = kritiker_check.messen(video)
            codes = [v["code"] for v in kritiker_check.code_sperren(m, {"hook": "Text nur in den Props"},
                                                                  {"zeilen": ["Comment FIRE now"]}, {"laenge": [1, 9]})]
            with self.subTest(name=name):
                self.assertEqual("frame0" in codes, leer)
        self.assertEqual([], [v for v in kritiker_check.code_sperren(   # ältere Messung ohne das Feld bleibt gültig
            dict(erster=1, laengste=2, dauer=20), {"hook": "x"}, {"zeilen": ["Comment FIRE now"]}, {}) if v["code"] == "frame0"])
