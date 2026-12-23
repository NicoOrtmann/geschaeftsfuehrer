import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto
import serie
import tryai_tricks
import kritiker_check


class Themenwahl(unittest.TestCase):
    def test_vor_dem_konzept(self):
        alt, neu = "ask for a step-by-step plan with times", "compare train fares by distance"
        with patch.object(serie, "gedaechtnis", return_value=[dict(thema=alt, titel="Lernplan")]), \
                patch.object(tryai_tricks, "IDEEN", [alt, neu]), \
                patch.object(tryai_tricks, "konzept", side_effect=StopIteration) as konzept:
            with self.assertRaises(StopIteration):
                tryai_tricks.bauen("ai-tricks", {}, alt)
            self.assertEqual(konzept.call_args.args[0], neu)
            with patch.object(tryai_tricks, "IDEEN", [alt]), self.assertRaises(kritiker_check.HarteSperre):
                tryai_tricks.bauen("ai-tricks", {}, alt)
            self.assertEqual(konzept.call_count, 1)
