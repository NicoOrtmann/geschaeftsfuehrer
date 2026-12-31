import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, team, tonabnahme


class Betrieb(unittest.TestCase):
    def test_textausfall(self):
        def antwort(url, *args, **kwargs):
            if url != auto.NVIDIA_TEXT_URL:
                raise RuntimeError("Probe")
            return args[2]
        with patch.object(auto, "env_key", side_effect=lambda k: "test" if k == "NVIDIA_API_KEY" else ""),                 patch.object(auto, "_chat", side_effect=antwort), patch.dict(auto._GESPERRT, clear=True):
            self.assertEqual(auto.llm("Test", nur_gemini=True), auto.NVIDIA_TEXT_MODELL)
            self.assertEqual(auto.llm("Test", nur_gemini=True, kritik=True), auto.NVIDIA_KRITIK)
            self.assertNotEqual(auto.NVIDIA_TEXT_MODELL, auto.NVIDIA_KRITIK)

    def test_ersatzquelle(self):
        satz = "The research vessel completed the ocean crossing in November."
        with patch.object(team.medien, "wikipedia", return_value=("Vessel", (satz+" ")*20, "test")):
            self.assertEqual(team.ersatz_aus_artikel("Vessel: falsch"), "Vessel: "+satz)
            self.assertEqual(team.ersatz_aus_artikel("Anderes: falsch"), "Anderes: falsch")

    def test_regulaer(self):
        self.assertTrue(getattr(sys, "offline_guard", False))
        o = ROOT / "gf/out/fixture/spanisch-lernplan-synthetisch"
        cfg = {"elevenlabs":{"voice_id":"Probe"}, "noten_sperre_aktiv": True}
        profil = tonabnahme.profil("elevenlabs", cfg)
        s = dict(stimme="elevenlabs", soll_motor="elevenlabs", stimmprofil=profil,
                 soll_profil=profil, zeilen=["Probe"], video_note=9, skript_note=8)
        def pruefe(**delta):
            (o/"script.json").write_text(json.dumps(s | delta))
            return tonabnahme.automatisch(o, "ai-tricks", cfg)
        self.assertEqual(pruefe(), (o/"video.mp4").read_bytes())
        self.assertIsNone(tonabnahme.geprueft(o,"ai-tricks"))
        self.assertIsNone(tonabnahme.automatisch(o,"geschichte",cfg))
        for falsch in [dict(skript_note=7), dict(video_note=7), dict(stimme="edge"),
                       dict(stimmprofil="falsch"), dict(ausweichstimme="ersatz")]:
            self.assertIsNone(pruefe(**falsch))
        import subprocess
        subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","sine=frequency=700:duration=35",
                        str(o/"voice.mp3")],check=True)
        self.assertIsNone(pruefe())
        (o/"voice.mp3").write_bytes(b"defekt")
        self.assertIsNone(pruefe())
