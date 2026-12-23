import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team
import kritiker_check


class Warnung(unittest.TestCase):
    def test_keine_wiederholung_unbelegter_warnung(self):
        for erlaubt in (["warnung", "frage"], ["warnung"]):
            with self.subTest(erlaubt=erlaubt), patch.object(team, "HOOK_PLAN", [erlaubt, []]), \
                    patch.object(team.beleg, "pruefe_hook", return_value={"ok": False, "grund": "ohne Beleg"}), \
                    patch.object(team, "ruf", return_value={"zeile": "Still unsupported."}) as ruf:
                d = {"zeilen": ["Never forget that five American colonists were killed."], "mechanismus": "warnung"}
                with self.assertRaises(kritiker_check.HarteSperre):
                    team.hook_belegen(d, "SOURCE TEXT: test", "geschichte", {}, runden=1)
                self.assertEqual("- frage:" in ruf.call_args.args[1], "frage" in erlaubt)
