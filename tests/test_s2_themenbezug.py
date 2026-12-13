"""Offline-Test: Thema und Quellartikel müssen inhaltlich zusammenpassen (Trockenlauf 12.12.: Aal mit Menschengesicht -> 'Eel River')."""

import os
import pathlib
import sys
import types
import unittest
from unittest.mock import patch

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)

import team

# Nachgebaut nach den echten Artikeln: Einleitung beschreibt das Thema des Artikels, Treffer stehen erst weiter hinten.
EEL_RIVER = ("Eel River (California)",
             "The Eel River is a major river, about 196 miles long, in northwestern California. The river and its "
             "tributaries form a large watershed that drains a rugged area of the Coast Ranges. " * 5
             + "Native fishermen caught salmon and lamprey here for thousands of years. Human settlement grew after 1850. "
               "A dam stands a few miles upstream, and the foot of the canyon floods each winter. " * 10,
             "https://en.wikipedia.org/wiki/Eel_River_(California)")
MARY_CELESTE = ("Mary Celeste",
                "Mary Celeste was a merchant brigantine that was discovered adrift and deserted in the Atlantic Ocean in "
                "1872. The ship was in seaworthy condition, but its crew and the single lifeboat were missing. " * 10,
                "https://en.wikipedia.org/wiki/Mary_Celeste")
HALIFAX = ("Halifax Explosion",
           "On the morning of 6 December 1917, the French cargo ship SS Mont-Blanc collided with a Norwegian vessel in the "
           "harbour of Halifax, Nova Scotia. The resulting blast devastated the Richmond district of the city. " * 10,
           "https://en.wikipedia.org/wiki/Halifax_Explosion")

AAL = "Three fishermen found a 14-foot eel with a human face on its head."


class ThemenbezugTest(unittest.TestCase):
    def test_titelname_ist_kein_beleg_fuer_ein_erfundenes_thema(self):
        self.assertFalse(team._passt(AAL, EEL_RIVER))

    def test_thema_mit_artikelnamen_passt(self):
        self.assertTrue(team._passt("The Halifax Explosion: A ship collision levelled a city in 1917.", HALIFAX))

    def test_satzthema_passt_wenn_die_einleitung_davon_handelt(self):
        self.assertTrue(team._passt("A ship was found drifting at sea with no crew aboard and the lifeboat missing.",
                                    MARY_CELESTE))

    def test_recherche_verwirft_falschen_artikel_vor_dem_faktenblatt(self):
        aufrufe = []

        def fake_ruf(rolle, prompt, *a, **k):
            aufrufe.append(rolle)
            return {"titel": "Eel River (California)"}

        with patch.object(team.medien, "wikipedia", return_value=EEL_RIVER), patch.object(team, "ruf", side_effect=fake_ruf):
            with self.assertRaisesRegex(RuntimeError, "keine belastbare Quelle"):
                team.recherche(AAL, "geschichte", {"quelle": "wikipedia"})
        self.assertEqual(aufrufe, ["Rechercheur"])   # nur die Titelfrage, kein Faktenblatt


if __name__ == "__main__":
    unittest.main()
