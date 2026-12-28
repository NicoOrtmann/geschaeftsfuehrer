"""Try AI: Autor und Kritiker bekommen dieselbe Einstiegsvorgabe, der Kritiker kennt seinen Prüfgegenstand."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team
import tryai_tricks as tricks

ZEILEN = ["Zwei Prompts, ein Unterschied.", "Kommentiere „PROMPT“, wenn du es ausprobierst"]


class Kritik(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(team, "HOOK_PLAN", [["ergebnis", "beleg", "geheimnis", "frage"], ["pov", "zahl"]]))
        self.enterContext(patch.object(team, "ROLLEN_LOG", [{"rolle": "Autor", "model": "writer"}]))
        self.prompts = []

        def ruf(rolle, prompt, *a, **k):
            self.prompts.append(prompt)
            team.ROLLEN_LOG.append({"rolle": rolle, "model": "judge"})
            return {"note": 8, "fixes": []}
        self.enterContext(patch.object(team, "ruf", side_effect=ruf))

    def test_autor_erfaehrt_gesperrte_typen(self):
        regel = tricks._hook_regel({"sprache": "de"})
        for teil in ("- ergebnis:", "BLOCKED for line 1 right now: pov, zahl", "digit"):
            self.assertIn(teil, regel)

    def test_kritiker_gleiche_vorgabe_und_nur_sprechertext(self):
        note, _ = tricks._skript_note({"zeilen": ZEILEN}, "writer", "ai-tricks", {"sprache": "de"})
        self.assertEqual((note, len(self.prompts)), (8, 1))
        for teil in ("ergebnis, beleg, geheimnis", "blocked right now: pov, zahl", "keyword comment CTA",
                     "only the spoken text", "1-10", "harsh", *ZEILEN):
            self.assertIn(teil, self.prompts[0])
        self.assertNotIn("your own criterion", self.prompts[0])   # hier gibt es nur einen Kritiker
