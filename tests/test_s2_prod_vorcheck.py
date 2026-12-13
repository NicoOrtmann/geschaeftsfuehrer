"""Der produktive Echoes-Einstieg nutzt den bereits freigegebenen Vorcheck-Rahmen."""

import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
import team


class ProduktionsVorcheck(unittest.TestCase):
    def test_echoes_start_behaelt_sechs_versuche(self):
        with patch.object(team, "_bauen") as vorcheck:
            team.bauen("geschichte", [])
            vorcheck.assert_called_once_with("geschichte", [], vorcheck_versuche=6)
