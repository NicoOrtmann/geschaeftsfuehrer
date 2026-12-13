"""Offline-Test: Echoes plant nur dokumentierte Ereignisse im Format 'Wikipedia-Artikeltitel: Hook' (Nico 13.12.)."""

import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)

import auto
import gehirn

ALT = ["A prisoner's cell was empty, but his fingerprint was on the inside of the window.",
       "Three fishermen found a 14-foot eel with a human face on its head.",
       "Mary Celeste: In 1872 a ship was found adrift with no one aboard"]
GEPLANT = ["Great Molasses Flood: In 1919 a wave of molasses killed 21 people in Boston",
           "A mummy's stomach contained a fresh apple, impossible to explain by science.",
           "Halifax Explosion: In 1917 a ship blast flattened a city district",
           "The strangest thing ever found in a lake: nobody can explain it and it is still there today"]


class ThemenformatTest(unittest.TestCase):
    def setUp(self):
        ordner = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.datei = ordner / "themen.json"
        self.enterContext(patch.object(gehirn, "THEMEN", self.datei))
        self.prompts = []

    def llm(self, prompt, **k):
        self.prompts.append(prompt)
        return json.dumps(GEPLANT)

    def schreiben(self, nische, offen):
        self.datei.write_text(json.dumps({nische: {"offen": list(offen), "erledigt": []}}), encoding="utf-8")

    def lesen(self, nische):
        return json.loads(self.datei.read_text(encoding="utf-8"))[nische]

    def test_echoes_ueberspringt_alte_saetze_ohne_artikelnamen(self):
        self.schreiben("geschichte", ALT + ["x"] * 0)
        thema = gehirn.naechstes_thema("geschichte", auto.NICHEN["geschichte"], self.llm)
        self.assertEqual(thema, ALT[2])
        b = self.lesen("geschichte")
        self.assertIn(ALT[0], b["erledigt"])
        self.assertIn(ALT[1], b["erledigt"])

    def test_echoes_planer_verlangt_artikeltitel_und_filtert(self):
        self.schreiben("geschichte", [])
        thema = gehirn.naechstes_thema("geschichte", auto.NICHEN["geschichte"], self.llm)
        self.assertIn("Wikipedia article title", self.prompts[0])
        self.assertEqual(thema, GEPLANT[0])
        b = self.lesen("geschichte")
        self.assertEqual(b["offen"], [GEPLANT[2]])

    def test_try_ai_bleibt_unveraendert(self):
        self.schreiben("ai-tricks", ["Ein Trick ohne Doppelpunkt"])
        thema = gehirn.naechstes_thema("ai-tricks", auto.NICHEN["ai-tricks"], self.llm)
        self.assertEqual(thema, "Ein Trick ohne Doppelpunkt")


if __name__ == "__main__":
    unittest.main()
