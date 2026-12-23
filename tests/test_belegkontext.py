import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team
import kritiker_check


class Belegkontext(unittest.TestCase):
    def test_letzte_korrektur_nur_mit_aktuellem_beleg(self):
        zitat = "About 57 people were killed."
        titel = "1980 eruption of Mount St. Helens"
        quelle = team.quelle_bauen(titel, "url", [zitat], [], [], zitat)
        for name in (titel, "Anderes Thema"):
            beleg = dict(titel=name, ok=True, belege=[zitat])
            with patch.object(team, "QUELL_TITEL", titel), patch.object(team, "HOOK_BELEG", beleg), \
                    patch.object(team.beleg, "pruefe_hook", return_value={"ok": False, "grund": "ohne Beleg"}), \
                    patch.object(team, "ruf", return_value={"zeile": "Why did 57 people die in 1980?"}) as ruf:
                with self.assertRaises(kritiker_check.HarteSperre):
                    team.hook_belegen({"zeilen": ["Why did 57 people die in 1980?"]}, quelle, "geschichte", {})
                self.assertIn("1980", ruf.call_args_list[0].args[1])
                self.assertIn(zitat, ruf.call_args.args[1])
                self.assertEqual("1980" in ruf.call_args.args[1], name != titel)
