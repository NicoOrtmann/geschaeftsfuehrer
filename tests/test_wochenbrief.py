import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import kritiker_check, team, wochenbrief as w

class Woche(unittest.TestCase):
    def setUp(self):
        self.v = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.dir = self.v / "01 Inbox" / "Muse" / "Recherche"
        self.dir.mkdir(parents=True)
        self.file = self.dir / "2026-12-27 Hype-Recherche.md"
        self.enterContext(patch.object(team, "HOOK_PLAN", [["beleg", "frage", "ergebnis"], ["zahl"]]))

    def read(self, channel="ai-tricks", date="2026-12-27"):
        return w.lesen(self.v, date, channel)

    def test_dates(self):
        self.assertEqual(self.read(), {})
        self.file.write_text("## Hook-Muster der Woche\nMuster Try AI: frage", encoding="utf8")
        self.assertFalse(self.read(date="2026-12-26"))
        self.assertTrue(self.read(date="2027-01-02"))
        self.assertFalse(self.read(date="2027-01-03"))
        self.assertFalse(self.read("geschichte"))
        self.file.write_bytes(b"\xff")
        self.assertFalse(self.read())

    def test_nur_kategorien(self):
        for line in ["Muster Try AI: frage, extern", "Muster Try AI: frage\nMuster Try AI: beleg",
                     "## Video-Ideen\nMuster Try AI: frage", "Muster Try AI: frage " + "x"*65536]:
            self.file.write_text("## Hook-Muster der Woche\n" + line, encoding="utf8")
            self.assertFalse(self.read())

    def test_ausweichmuster(self):
        self.file.write_text("## Hook-Muster der Woche\nMuster Echoes: zahl, frage\nPrivater Freitext", encoding="utf8")
        info = self.read("geschichte")
        cfg = {"_muse":info, "experiment":"Ändere den Hook zu einem zählenden Einstieg"}
        team.einstieg_planen(cfg)
        self.assertEqual(info, {"datum":"2026-12-27", "muster":["zahl","frage"], "vorgabe":"frage"})
        self.assertEqual(team.HOOK_PLAN, [["frage","beleg","ergebnis"],["zahl"]])
        self.assertEqual(cfg["experiment"], "")

    def test_bestand(self):
        self.file.write_text("## Hook-Muster der Woche\n**Ergebnis in Sekunde 1 (Try AI).**\n"
                             "**Behauptung + Zahl im ersten Frame.** History-Hooks", encoding="utf8")
        a,b = self.read(), self.read("geschichte")
        for info in (a,b):
            team.einstieg_planen({"_muse":info})
        self.assertEqual(a["vorgabe"], "ergebnis")
        self.assertIsNone(b["vorgabe"])
        self.assertEqual(team.HOOK_PLAN[0], ["ergebnis","beleg","frage"])

    def test_bericht(self):
        rows = [dict(nische="geschichte", muse=dict(vorgabe="frage", treffer=True), post="Posten aus"),
                dict(nische="geschichte", muse=dict(vorgabe=None), post="gepostet")]
        self.assertIn("Brief in 2 Versuchen, Vorgabe 1, im fertigen Einstieg passend 1, davon als gepostet gemeldet 0", w.bericht(rows))

    def test_vault_bis_tagesbericht(self):
        import gf, auto, os, lernen
        self.file.write_text("## Hook-Muster der Woche\nMuster Try AI: frage\nPrivate Probe", encoding="utf8")
        for obj, key, value in [(gf, "VAULT", self.v), (gf, "HEUTE", "2026-12-27"),
                                (gf, "LOG", self.v / "logs"), (gf, "PLAN", self.v / "plan.json"),
                                (auto, "STATE", self.v / "state.json"), (auto, "OUT", self.v / "out")]:
            self.enterContext(patch.object(obj, key, value))
        self.enterContext(patch.dict(auto.NICHEN, {"ai-tricks": {}}))
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN":"0"}))
        def fake(nische, bisher):
            team.einstieg_planen(dict(auto.NICHEN[nische]))
            out = auto.OUT / nische / "probe"
            out.mkdir(parents=True)
            (out / "script.json").write_text('{"zeilen":["Was ist das?"]}', encoding="utf8")
            return "probe", {"ok": True}, False
        with patch.object(lernen, "main"), patch.object(team, "bauen", side_effect=fake), \
             patch.object(gf, "poste", return_value="Posten aus"), patch.object(gf, "_archivieren", return_value=None):
            gf._produziere("ai-tricks", {"termin_id": None})
        events = gf._tag(gf.HEUTE)
        self.assertNotIn("Private Probe", str(events))
        self.assertIn("Vorgabe 1, im fertigen Einstieg passend 1", w.bericht(events))

    def test_beleg_und_rotation(self):
        for ok in (True, False):
            with patch.object(team, "hook_belegen", side_effect=lambda d,*a,**kw:d) as proof, \
                 patch.object(team, "ruf", return_value={"zeile":"What went wrong?"}), \
                 patch.object(team, "faktenpruefer", return_value=(ok, [])):
                d = {"zeilen":["In 1906 the city burned.", "Next line"]}
                if ok:
                    result = team.finaler_einstieg(d, "", "geschichte", {})
                    self.assertEqual(result["mechanismus"], "frage")
                else:
                    with self.assertRaises(kritiker_check.HarteSperre):
                        team.finaler_einstieg(d, "", "geschichte", {})
                self.assertEqual(proof.call_count, 2)
                self.assertEqual(proof.call_args.kwargs["runden"], 0)

    def test_belegumbau_ohne_rotationswechsel(self):
        def umbauen(d, *args):
            d["zeilen"][0] = "Was the report real?"
            return d
        with patch.object(team, "hook_belegen", side_effect=umbauen), \
             patch.object(team, "faktenpruefer", return_value=(False, [])) as check:
            with self.assertRaises(kritiker_check.HarteSperre):
                team.finaler_einstieg({"zeilen":["What happened?"]}, "", "geschichte", {})
            check.assert_called_once()

    def test_gesperrt_bleibt_gesperrt(self):
        with patch.object(team, "hook_belegen", side_effect=lambda d,*a,**kw:d), \
             patch.object(team, "ruf", return_value={"zeile":"In 1906 the city burned."}) as call:
            with self.assertRaises(kritiker_check.HarteSperre):
                team.finaler_einstieg({"zeilen":["In 1906 the city burned."]}, "", "geschichte", {})
            self.assertEqual(call.call_count, 2)
