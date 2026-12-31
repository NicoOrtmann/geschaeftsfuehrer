import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1] / "gf"
sys.path.insert(0, str(root))
import stimmen, tonabnahme

class Profile(unittest.TestCase):
    def test_reserve(self):
        import gf, os
        with patch.object(gf, "CI", True), patch.dict(os.environ, {"GF_POSTEN": "1"}), patch.object(gf, "log") as log:
            tid, = [k for k, extra in gf.termine.tagesplan(gf.HEUTE).items() if extra]
            gf._produziere("geschichte", {"termin_id": tid})
            self.assertIn("Reserve", log.call_args.kwargs["post"])
            self.assertTrue(log.call_args.kwargs["sperrt"])

    def test_b(self):
        channels = json.loads((root / "nischen.json").read_text(encoding="utf-8"))
        for channel, expected in (("ai-tricks", ("Ben", .30, .62, 1.01)),
                                  ("geschichte", ("David", .32, .56, .97))):
            cfg = dict(channels[channel], noten_sperre_aktiv=True)
            el = cfg["elevenlabs"]
            self.assertEqual(tuple(el[k] for k in ("name", "stability", "style", "speed")), expected)
            self.assertEqual((el["modell"], el["similarity"]), ("eleven_v4", .8))
            self.assertTrue(cfg["nur_elevenlabs"])
            expected_id = tonabnahme.profil("elevenlabs", cfg)
            for key in ("style", "speed", "stability", "similarity", "modell", "voice_id"):
                other = dict(cfg, elevenlabs={**el, key: "different"})
                self.assertNotEqual(expected_id, tonabnahme.profil("elevenlabs", other))
            with patch.object(stimmen, "sprechfassung") as fallback:
                with self.assertRaisesRegex(RuntimeError, "Skript-Note"):
                    stimmen.stimme(["probe"], cfg, root, "probe", 7)
                for reason in ("Tageslimit", "Dienstfehler"):
                    with patch("elevenlabs.tts", side_effect=RuntimeError(reason)):
                        with self.assertRaisesRegex(RuntimeError, reason):
                            stimmen.stimme(["probe"], cfg, root, "probe", 9)
                self.assertEqual(stimmen.LETZTE_INFO["soll_profil"], expected_id)
                fallback.assert_not_called()
