import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team


class Einzeltrick(unittest.TestCase):
    def test_liste_nur_bei_echoes(self):
        for kanal in ("ai-tricks", "geschichte"):
            with patch.object(team, "HOOK_PLAN", [None, []]), patch.object(team.serie, "gedaechtnis", return_value=[]):
                team.gedaechtnis_laden(kanal)
                self.assertEqual("liste" in team.HOOK_PLAN[0], kanal == "geschichte")
                self.assertEqual("liste" in team.HOOK_PLAN[1], kanal == "ai-tricks")
