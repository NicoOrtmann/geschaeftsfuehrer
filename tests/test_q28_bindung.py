"""Bindung von Belegen, Bild- und Tonmaterial ohne neue Mediendateien."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, kritiker_check as kc, team, tonabnahme


class Bindung(unittest.TestCase):
    def setUp(self):
        self.ordner = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.script = {"zeilen":["When?", "Comment FIRE now"]}
        self.urteil = {"messung":{"erster":1, "laengste":3, "dauer":25}}

    def test_nur_markierte_zeile_ohne_index(self):
        original = {"zeilen":["Old hook", "Main text", "Comment TEST"]}
        with patch.object(team, "ruf", return_value={"neu":{"0":"0. New hook", "1":"Changed", "2":42}}):
            d = team.korrektor(original, "Q", "geschichte", {}, [{"zeile":0}])
        self.assertEqual(d["zeilen"], ["New hook","Main text","Comment TEST"])
        self.assertEqual(original["zeilen"][0], "Old hook")

    def test_gleiche_korrektur_keine_neue_faktenlotterie(self):
        d = {"zeilen":["Title", "Claim", "Comment TEST"]}
        with patch.object(team, "faktenpruefer", side_effect=[(False,[{"zeile":1}]), (True,[])]) as check, \
                patch.object(team, "korrektor", return_value=dict(d, zeilen=list(d["zeilen"]))):
            self.assertFalse(team._endfassung_pruefen(d, "Q", "geschichte", {})[1])
            check.assert_called_once()

    def test_sichtbares_cover_statt_verdecktem_titel(self):
        for text, block in (("When?",False), ("",True), ("Old title",True)):
            with self.subTest(text=text):
                props = {"cover":{"hook":text, "e":1.6}, "hook":"Old title"}
                self.assertEqual(kc.hook_text(props), text)
                self.assertEqual(bool(kc.code_sperren(self.urteil["messung"], props, self.script, {})), block)

    def test_wortzeiten_gegen_stimme(self):
        zeiten = [(0.2351, 0.785, "When?"), (2, 2.45, "Comment"), (2.5, 3, "FIRE"), (3, 4, "now")]
        pruefen = kc.sperren_fuer(self.ordner, self.script, {}, woerter=zeiten)
        for fall in ("korrekt", "verschoben", "anderer Text", "fehlt", "rückwärts", "nicht endlich"):
            with self.subTest(fall=fall):
                w = [{"s":round(s,3), "e":e, "t":t} for s,e,t in zeiten]
                if fall == "verschoben":
                    w[0].update(s=1.235, e=1.785)
                elif fall == "anderer Text":
                    w[0]["t"] = "Why?"
                elif fall == "fehlt":
                    w.pop()
                elif fall == "rückwärts":
                    w[1]["e"] = 1.5
                elif fall == "nicht endlich":
                    w[0]["s"] = float("nan")
                (self.ordner/"props.json").write_text(json.dumps({"audio":"jobs/probe/voice.mp3","hook":"When?", "woerter":w}))
                codes = [p["code"] for p in pruefen(self.urteil)]
                self.assertEqual(codes, [] if fall == "korrekt" else ["untertitel"])

    def test_stumm_trotz_richtigem_profil(self):
        cfg = auto.NICHEN["ai-tricks"]
        p = tonabnahme.profil("elevenlabs",cfg)
        script = dict(self.script, stimme="elevenlabs", soll_motor="elevenlabs", stimmprofil=p,
                      soll_profil=p, skript_note=8, video_note=9)
        (self.ordner/"script.json").write_text(json.dumps(script))
        (self.ordner/"video.mp4").write_bytes(b"test")
        import numpy as np
        laut = np.random.default_rng(42).integers(-3000, 3000, 16000, dtype=np.int16).tobytes()
        stumm = bytes(len(laut))
        for stimme, mix, ok in [(laut, laut, True), (stumm, laut, False), (laut, stumm, False)]:
            with patch.object(tonabnahme.subprocess, "run", side_effect=[
                tonabnahme.subprocess.CompletedProcess([],0,stdout=x) for x in (stimme,mix)]):
                self.assertEqual(tonabnahme.automatisch(self.ordner, "ai-tricks", cfg) is not None, ok)
