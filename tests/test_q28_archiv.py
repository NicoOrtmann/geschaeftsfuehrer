"""Lokale Bildübergabe und Vergleich des tatsächlich gelesenen Anfangsbilds."""
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import warnings

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path.cwd() / "gf"))
from PIL import Image
import kritiker_check
import remotion_echoes


class Archiv(unittest.TestCase):
    def test_bilddatei_nach_masspruefung_geschlossen(self):
        with patch.object(Image, "open") as laden:
            bild = laden.return_value
            bild.__enter__.return_value = bild
            bild.size = (540, 960)
            self.assertEqual(remotion_echoes._masse("probe"), (540, 960))
            bild.__exit__.assert_called_once()
            laden.side_effect = OSError("fehlt")
            self.assertEqual(remotion_echoes._masse("fehlt"), (0, 0))

    def test_anfangsbild_gleiche_und_umgekehrte_kanten(self):
        def messen(werte):
            png = io.BytesIO()
            Image.frombytes("L", (3, 2), bytes(werte)).save(png, "PNG")
            with patch.object(kritiker_check.subprocess, "run") as lesen:
                lesen.return_value.stdout = png.getvalue()
                return kritiker_check.frame0_hash("probe", n=2)

        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            a = messen([255, 0, 255, 0, 255, 0])
            b = messen([0, 255, 0, 255, 0, 255])
            self.assertEqual((a, b), ("9", "6"))
            self.assertEqual(kritiker_check.hash_abstand(a, a), 0)
            self.assertEqual(kritiker_check.hash_abstand(a, b), 4)
