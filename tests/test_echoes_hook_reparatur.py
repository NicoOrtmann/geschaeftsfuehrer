import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))

import team

TITEL = "Valley Railway Survey"
ORIGINAL = TITEL + ": Nine abandoned stations concealed secret gold"
NEU = "The crew documented six abandoned stations"
ZITAT = "The crew documented six abandoned stations along the eastern route."
TEXT = " ".join(
    [
        ZITAT,
        "A surveyor led the expedition in October.",
        "The western route ran alongside the river.",
        "A newspaper published a map of the railway.",
    ]
    * 10
)
FAKTEN = [
    "The crew documented six abandoned stations along the eastern route.",
    "A surveyor led the expedition in October.",
    "The western route ran alongside the river.",
]
CFG = {"quelle": "wikipedia"}


class HookReparatur(unittest.TestCase):
    def setUp(self):
        team.HOOK_BELEG.clear()
        team.TORE.clear()
        self.aufrufe = []
        self.neue_zeile = NEU
        self.neuer_beleg = True
        self.zitatnummern = [1]
        self.faktennummern = [1, 2, 3]
        self.offen = []
        self.enterContext(patch.object(team, "BISHER", [], create=True))
        self.ersatz = self.enterContext(patch.object(team, "themen_wahl", return_value=None))
        self.artikel = self.enterContext(
            patch.object(team.medien, "wikipedia", return_value=(TITEL, TEXT, "https://example.test/railway"))
        )
        self.enterContext(patch.object(team, "ruf", side_effect=self.rollen))

    def rollen(self, rolle, prompt, *args, **kwargs):
        self.aufrufe.append((rolle, prompt))
        if rolle == "Rechercheur":
            if kwargs["key"] == "titel":
                return {"titel": TITEL}
            return {"fakten": self.faktennummern if "Return their numbers" in prompt else FAKTEN, "offen": self.offen}
        if rolle == "Beleg-Pruefer":
            if kwargs["key"] == "nummern":
                self.assertIn(ZITAT, prompt)
                return {"belegt": self.neuer_beleg, "nummern": self.zitatnummern}
            return {"belegt": False, "zitate": []}
        if rolle == "Themenhook-Korrektor":
            return {"zeile": self.neue_zeile}
        self.fail(f"Unerwartete Rolle: {rolle}")

    def korrekturen(self):
        return [prompt for rolle, prompt in self.aufrufe if rolle == "Themenhook-Korrektor"]

    def test_passender_artikel_bleibt_nach_korrektur(self):
        thema, url, quelle = team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG)
        self.assertEqual(thema, f"{TITEL}: {NEU}")
        self.assertEqual(url, "https://example.test/railway")
        belegzeile = quelle.splitlines()[2]
        self.assertTrue(belegzeile.startswith(f'- "{ZITAT}'))
        self.assertIn(belegzeile[3:-1], TEXT)
        self.assertEqual(team.HOOK_BELEG["thema"], thema)
        self.assertEqual(self.artikel.call_count, 1)
        self.assertEqual(len(self.korrekturen()), 1)
        self.assertIn(ZITAT, self.korrekturen()[0])
        fakten_prompt = [p for r, p in self.aufrufe if r == "Rechercheur"][-1]
        self.assertIn(thema, fakten_prompt)
        self.assertNotIn(ORIGINAL, fakten_prompt)
        self.ersatz.assert_not_called()

    def test_korrektur_mit_worttreffern_und_verneintem_pruefer_bleibt_gesperrt(self):
        self.neuer_beleg = False
        with self.assertRaisesRegex(RuntimeError, "Kernaussage nicht belegt"):
            team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertEqual(len(self.korrekturen()), 1)
        self.assertFalse(any("Write a fact sheet" in p for _, p in self.aufrufe))

    def test_erfundene_zitatnummer_traegt_die_neufassung_nicht(self):
        self.zitatnummern = [0, 100, True, "1"]
        with self.assertRaisesRegex(RuntimeError, "Kernaussage nicht belegt"):
            team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertEqual(len(self.korrekturen()), 1)

    def test_korrektur_mit_unbelegter_zahl_bleibt_trotz_prueferfreigabe_gesperrt(self):
        self.neue_zeile = "The crew documented nine abandoned stations"
        with self.assertRaisesRegex(RuntimeError, "Kernaussage nicht belegt"):
            team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertEqual(len(self.korrekturen()), 1)

    def test_komplett_belegfremder_hook_hat_keine_korrekturgrundlage(self):
        with self.assertRaisesRegex(RuntimeError, "Kernaussage nicht belegt"):
            team.recherche_mit_ersatz(f"{TITEL}: Astronauts rescued trapped whales", "geschichte", CFG, versuche=1)
        self.assertEqual(self.korrekturen(), [])

    def test_korrigierter_hook_braucht_weiterhin_drei_verschiedene_belegte_fakten(self):
        self.faktennummern = [1, 1, 999, "2"]
        with self.assertRaisesRegex(RuntimeError, "nur 1 Fakten"):
            team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertEqual(len(self.korrekturen()), 1)

    def test_reparatur_gibt_keinen_modellfreitext_als_offen_weiter(self):
        unbewiesen = "The western route ran alongside an erupting volcano."
        self.offen = [unbewiesen]
        _, _, quelle = team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertNotIn(unbewiesen, quelle)

    def test_abkuerzung_zaehlt_nicht_als_zusaetzlicher_fakt(self):
        for satz in (
            "A surveyor named Dr. Avery led the expedition in October.",
            "The surveyors boarded train No. 5 after dawn at the eastern station.",
        ):
            with self.subTest(satz=satz):
                artikel = " ".join([ZITAT, satz] * 12)
                self.artikel.return_value = (TITEL, artikel, "https://example.test/railway")
                with self.assertRaisesRegex(RuntimeError, "nur 2 Fakten"):
                    team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)

    def test_unpassender_artikel_kommt_nicht_zum_korrektor(self):
        self.artikel.return_value = ("Bronze Horses", ("Bronze horses stood in the garden. " * 40), "https://example.test/other")
        with self.assertRaisesRegex(RuntimeError, "keine belastbare Quelle"):
            team.recherche_mit_ersatz(ORIGINAL, "geschichte", CFG, versuche=1)
        self.assertEqual(self.korrekturen(), [])

    def test_bereits_belegter_hook_bleibt_unveraendert(self):
        thema = f"{TITEL}: {NEU}"
        self.assertEqual(team.recherche_mit_ersatz(thema, "geschichte", CFG)[0], thema)
        self.assertEqual(self.korrekturen(), [])


if __name__ == "__main__":
    unittest.main()
