from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import gf, kritiker_check, post, stimmen, tonabnahme


class Ton(unittest.TestCase):
    def setUp(self):
        def setze(obj, name, wert):
            self.enterContext(patch.object(obj, name, wert))
        def mock(obj, name, wert=None):
            return self.enterContext(patch.object(obj, name, return_value=wert))
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.o = root / "out" / "geschichte" / "test"
        self.o.mkdir(parents=True)
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN":"1", "GITHUB_ACTIONS":"false"}))
        setze(gf, "ROOT", root)
        setze(post, "OUT", root / "out")
        setze(post, "POSTED", root / "posted.json")
        setze(post, "KONTEN", {"test": {"aktiv": True, "accountId": "test", "nischen":["geschichte"]}})
        setze(tonabnahme, "REGISTER", root / "belege.json")
        (root / "konten.json").write_text(json.dumps(post.KONTEN))
        mock(gf, "log")
        mock(post, "log")
        mock(gf, "zustand_sichern")
        mock(kritiker_check, "letzte_posts", [])
        mock(kritiker_check, "harte_sperren", (None, "h"))
        self.serie = mock(gf, "serie_sperre", (None, "h"))
        self.api = mock(post, "api", (200, {"id":"test"}))
        self.upload = mock(post, "hochladen", "lokal")
        (self.o / "qc.json").write_text('{"ok":true}')
        (self.o / "caption.txt").write_text("Probe")
        self.mp4 = self.o / "video.mp4"
        self.ton = self.o / "voice.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=600", "-t", "1",
                        str(self.ton)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=128x128", "-i", str(self.ton),
                        "-t", "1", str(self.mp4)], check=True)
        profil = tonabnahme.profil("elevenlabs", {"elevenlabs":{"voice_id":"Probe"}})
        self.s = dict(stimme="elevenlabs", soll_motor="elevenlabs", stimmprofil=profil,
                      soll_profil=profil, ausweichstimme=None, video_note=9)
        self.video = self.mp4.read_bytes()
        self.beleg = dict(abgenommen=True, zeit="2026-12-17T10:00:00+01:00", kanal="geschichte",
                          motor="elevenlabs", profil=profil, stimme_sha256=hashlib.sha256(self.ton.read_bytes()).hexdigest(),
                          ton_sha256=tonabnahme.tonspur(self.mp4), stimmprobe="Probe 0s", pausen="Probe 0s",
                          untertitel="Probe 0s", demo_oder_bildquelle="Testbild 0s", schluss="Probe 1s")
        self.schreibe()

    def schreibe(self, **aenderung):
        (self.o / "script.json").write_text(json.dumps(self.s | aenderung))
        tonabnahme.REGISTER.write_text(json.dumps({hashlib.sha256(self.video).hexdigest():self.beleg}))

    def sperrt(self):
        self.assertIn("gesperrt", gf.poste("geschichte", self.o).lower())
        post.run()
        self.upload.assert_not_called()
        self.api.assert_not_called()
        self.assertFalse(post.POSTED.exists())

    def test_ersatz_und_unbekannt(self):
        for note in [10, 9]:
            self.schreibe(stimme="edge", ausweichstimme="skript_note_unter_8", video_note=note)
            self.sperrt()
        for felder in [dict(stimme=None), dict(soll_motor="edge"), dict(stimmprofil="anders"),
                       dict(ausweichstimme="reserve"), dict(stimme="unbekannt", soll_motor="unbekannt")]:
            self.schreibe(**felder)
            self.sperrt()

    def test_spur_und_render(self):
        self.mp4.write_bytes(self.video + b"anderer Render")
        self.sperrt()
        self.mp4.write_bytes(self.video)
        self.ton.write_bytes(b"andere Spur")
        self.sperrt()
        self.ton.unlink()
        self.sperrt()

    def test_keine_tonspur_trotz_passendem_dateihash(self):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=s=128x128", "-t", "1",
                        str(self.mp4)], check=True)
        self.video = self.mp4.read_bytes()
        self.schreibe()
        self.sperrt()

    def test_freigabe_fehlt(self):
        tonabnahme.REGISTER.unlink()
        self.sperrt()
        for k, v in [("abgenommen",False), ("profil","fremd"), ("ton_sha256","falsch"), ("kanal","ai-tricks"),
                     ("zeit",""), ("pausen","")]:
            with patch.dict(self.beleg, {k:v}):
                self.schreibe()
                self.sperrt()

    def test_nur_testadapter(self):
        self.assertIn("gepostet", gf.poste("geschichte", self.o))
        self.upload.assert_called_once_with(self.video)
        self.api.assert_called_once()

    def test_sperre_bleibt(self):
        (self.o / "SPERREN").write_text("Quelle fehlt")
        self.sperrt()
        with patch.dict(os.environ, {"GF_POSTEN":"0"}), patch.object(gf, "entwurf_merken", return_value="Entwurf"):
            self.assertEqual(gf.poste("geschichte", self.o), "Entwurf")
            post.run()
        self.upload.assert_not_called()

    def test_ausweichmerkmal(self):
        with patch.object(stimmen, "sprechfassung", return_value=(self.ton, [])), patch.object(stimmen.subprocess, "run"):
            _, motor, _ = stimmen.stimme(["Test"], {"elevenlabs":{"voice_id":"Probe"}, "noten_sperre_aktiv": True}, self.o, "Test", skript_note=7)
            self.assertEqual(stimmen.LETZTE_INFO["soll_motor"], "elevenlabs")
            self.assertEqual(stimmen.LETZTE_INFO["ausweichstimme"], "skript_note_unter_8")
            self.assertEqual(motor, "gemini")
            self.assertNotEqual(stimmen.LETZTE_INFO["stimmprofil"], stimmen.LETZTE_INFO["soll_profil"])
