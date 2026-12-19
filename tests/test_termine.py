from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import gf, termine, auto, team, kritiker_check

TAG = "2026-12-16"
PLAN = termine.tagesplan(TAG)


def ereignis(i, post=None, nr=1):
    uhr, kanal = termine.PLAN[i]
    return dict(nische=kanal, ereignis="video" if post else "fehler", post=post,
                **termine.dispatch(kanal, f"{TAG}T{uhr}:00+01:00", f"run{i}", nr))


class Termine(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, value in [("GF_VAULT", self.tmp), ("LOG", self.tmp / "log"), ("HEUTE", TAG),
                            ("PLAN", self.tmp / "plan.json")]:
            self.enterContext(patch.object(gf, name, value))
        self.enterContext(patch.object(gf, "_push", side_effect=AssertionError))
        self.enterContext(patch.object(auto, "llm", side_effect=AssertionError))
        self.enterContext(patch.object(gf, "kalibrierung_stand", return_value="Test"))

    def test_wiederholung(self):
        z = [ereignis(0), ereignis(0, nr=2), ereignis(0, "gepostet", 3)]
        b = termine.bilanz({z[0]["termin_id"]:False}, z + z)
        self.assertEqual((b["versuche"], b["regulaer"]), (3, Counter(gemeldet=1)))
        self.assertEqual(b["regulaer"]["öffentlich bestätigt"], 0)
        self.assertEqual(b["ausfallquote"], 0)

    def test_16_12_zwei_getrennte_quellen(self):
        roh = [{"ereignis":"fehler"}] * 13 + [{"ereignis":"video","post":p} for p in ("gesperrt", "gepostet")]
        laeufe = [ereignis(i, "gepostet" if i == 5 else None) for i in range(8) if i != 4]
        b = termine.bilanz(PLAN, laeufe)
        self.assertEqual(b["regulaer"], Counter(Fehler=5, gemeldet=1, unbekannt=1))
        self.assertEqual(b["reserve"], Counter(Fehler=1))
        self.assertIsNone(b["ausfallquote"])
        for spaet in [[], [{"ereignis":"fehler","fehler":"Quelle"}] * 2]:
            tage = roh + spaet
            with patch.object(gf, "_tag", side_effect=lambda d: tage if d == TAG else []):
                text, alarme = gf.ueberwachung(TAG, pushen=False)
            self.assertIn("Terminquote offen", text)
            self.assertIn("Technische Ereignisquote", text)
            self.assertNotIn("93 %", text.split("Technische Ereignisquote")[0])
            self.assertEqual(alarme, [])
            self.assertEqual(termine.bilanz(PLAN, laeufe + tage)["regulaer"], b["regulaer"])
            self.assertEqual(termine.bilanz(PLAN, tage)["unzugeordnet"], 15 + len(spaet))
        self.assertEqual(len(roh), 15)

    def test_dispatch_vertrag_und_erzeugung(self):
        diff = (ROOT / "docs/dispatch.diff").read_text(encoding="utf-8")
        self.assertIn('f"geplant={t.isoformat()}"', diff)
        self.assertIn("GF_GEPLANT: " + "$" + "{{ github.event.inputs.geplant }}", diff)
        takt = (ROOT / ".github/workflows/takt.yml").read_text(encoding="utf-8")
        for uhr, kanal in termine.PLAN:
            self.assertIn(f'("{uhr}", "produziere", "{kanal}")', takt)
        import types
        with patch.dict(os.environ, {"GF_POSTEN":"0", "GF_GEPLANT":TAG+"T09:07:00+01:00",
                                     "GITHUB_RUN_ID":"42","GITHUB_RUN_ATTEMPT":"2"}), \
                patch.dict(sys.modules, {"lernen":types.SimpleNamespace(main=lambda: None)}), \
                patch.object(auto, "STATE", self.tmp/"state"), patch.object(auto, "NICHEN", {"geschichte":{}}), \
                patch.object(team, "bauen", side_effect=[RuntimeError("Probe"), kritiker_check.HarteSperre("Probe")]), \
                patch("time.sleep"), patch.object(gf.traceback, "print_exc"):
            gf.produziere("geschichte")
            zeilen = gf._tag(TAG)
            self.assertEqual([z["versuch"] for z in zeilen], [1,2])
            self.assertEqual({z["lauf_id"] for z in zeilen}, {"42/2/geschichte"})
            self.assertEqual({z["termin_id"] for z in zeilen}, {next(iter(PLAN))})
            self.assertEqual(gf.timeoutdaten("geschichte")["versuch"], 3)
        with patch.dict(os.environ, {"GF_GEPLANT":""}):
            self.assertIsNone(gf.laufdaten("geschichte", 1)["termin_id"])

    def test_widersprueche(self):
        z = ereignis(0)
        for falsch in [dict(z, post="gepostet", ereignis="video"), dict(z, termin_id="falsch"),
                       dict(z, geplant=None), dict(ereignis(1), lauf_id=z["lauf_id"])]:
            b = termine.bilanz(PLAN, [z, falsch])
            self.assertGreater(b["konflikte"], 0)
            self.assertIsNone(b["ausfallquote"])
            self.assertEqual(b["regulaer"]["unbekannt"], 7)

    def test_zeitumstellung(self):
        tid = lambda t: termine.termin_id("2026-"+t, "geschichte")
        self.assertNotEqual(tid("10-25T02:30+02:00"), tid("10-25T02:30+01:00"))
        for t in ("03-29T02:30+01:00", "03-29T02:30+02:00", "10-25T02:30", "06-14T09:07+01:00"):
            with self.assertRaises(ValueError):
                tid(t)
        self.assertIn("07:07", tid("06-14T09:07+02:00"))

    def test_zustaende_und_bericht(self):
        gruppen = ["gesperrt", "Posten aus", "Tageslimit", "gepostet", "gepostet"]
        z = [ereignis(i, post) for i, post in enumerate(gruppen)]
        z[-1].update(oeffentlich_bestaetigt=True, plattform_beleg="Test")
        b = termine.bilanz(PLAN,z)
        self.assertEqual(b["regulaer"], Counter({"gesperrt":1,"Test":1,"Limit":1,"gemeldet":1,
                                                "öffentlich bestätigt":1,"unbekannt":2}))
        gf.bericht()
        self.assertIn("Terminquote offen", (self.tmp / "letzter_bericht.md").read_text(encoding="utf-8"))
        with patch.object(gf, "_tag", return_value=[ereignis(i) for i in range(8)]):
            text, alarm = gf.ueberwachung(TAG, pushen=False)
        self.assertIn("Reguläre Ausfälle 100%", text)
        self.assertEqual(len(alarm),1)
