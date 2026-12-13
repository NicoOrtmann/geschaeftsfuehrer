"""Offline-Test für die Quellensperre vor Skript, Stimme und Render."""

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
import kritiker_check
import team


class AutorErreicht(Exception):
    pass


class QuellensperreTest(unittest.TestCase):
    def setUp(self):
        zustand = self.enterContext(tempfile.TemporaryDirectory())
        state = pathlib.Path(zustand) / "state.json"
        state.write_text(json.dumps({"geschichte_quellen": ["Bekannte Quelle"]}), encoding="utf-8")
        self.enterContext(patch.object(auto, "STATE", state))
        self.themenwahl = self.enterContext(patch.object(team, "themen_wahl", side_effect=["Thema 1", "Thema 2", "Thema 3"]))
        self.bilder = self.enterContext(patch.object(team.medien, "artikel_bilder", return_value=[
            {"url": f"bild-{i}", "jahr": 1994} for i in range(8)
        ]))
        self.enterContext(patch.object(team.medien, "commons", return_value=[]))
        self.autor = self.enterContext(patch.object(team, "autor", side_effect=AutorErreicht))

    def recherche_mit_quellen(self, quellen):
        auswahl = iter(quellen)

        def fake_recherche(thema, nische, cfg):
            team.QUELL_TITEL = next(auswahl)
            return f"{thema} 1994", "https://example.test/quelle", "FACT SHEET:\n- 1994"

        return patch.object(team, "recherche_mit_ersatz", side_effect=fake_recherche)

    def test_dritte_doppelte_quelle_wird_vor_dem_skript_gesperrt(self):
        with self.recherche_mit_quellen(["Bekannte Quelle"] * 3) as recherche:
            with self.assertRaisesRegex(kritiker_check.HarteSperre, "Quelle schon benutzt"):
                team._bauen("geschichte", [])

        self.assertEqual(self.themenwahl.call_count, 3)
        self.assertEqual(recherche.call_count, 3)
        self.bilder.assert_not_called()
        self.autor.assert_not_called()

    def test_dritte_neue_quelle_kann_den_bildvorcheck_bestehen(self):
        with self.recherche_mit_quellen(["Bekannte Quelle", "Bekannte Quelle", "Neue Quelle"]) as recherche:
            with self.assertRaises(AutorErreicht):
                team._bauen("geschichte", [])

        self.assertEqual(recherche.call_count, 3)
        self.bilder.assert_called_once_with("Neue Quelle")
        self.autor.assert_called_once()
        self.assertEqual(self.autor.call_args.args[0], "Thema 3 1994")


if __name__ == "__main__":
    unittest.main()
