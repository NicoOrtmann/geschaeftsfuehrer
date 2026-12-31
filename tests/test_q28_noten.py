"""Echte JSON-Normalisierung, Rollen und Stimmgrenze mit Attrappen."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, team, stimmen, elevenlabs


class Noten(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(team.gehirn, "system_prompt", return_value=""))
        self.enterContext(patch.object(auto, "LETZTES_MODELL", [None]))
        self.enterContext(patch.object(team, "ROLLEN_LOG", [{"rolle": "Autor", "model": "writer"}]))

    def runde(self, antworten, kurz=False, modell="judge", texte=("A", "B")):
        gefragt = []
        def antwort(prompt, **kwargs):
            self.assertTrue(kwargs["kritik"])
            name = next(n for n in team.KRITIKER if n in prompt)
            gefragt.append(name)
            if kurz and prompt.startswith("You are"):
                raise RuntimeError("Probe")
            auto.LETZTES_MODELL[0] = modell
            return json.dumps({"scores": antworten[list(team.KRITIKER).index(name)]})
        with patch.object(auto, "llm", side_effect=antwort):
            result = team.kritiker_runde([dict(zeilen=[t]) for t in texte], "SOURCE", "geschichte", {})
        return result, gefragt

    def test_vergleichbar_beide_wege(self):
        for kurz in (False, True):
            for falsch in ([10], [10, 10, 10], [], "99", {}, [8, None], [False, 9], [9, True],
                           [float("nan"), 9], [9, float("inf")], [0, 9], [11, 9], ["x", 10]):
                with self.subTest(kurz=kurz, falsch=falsch):
                    (best, urteile, note), _ = self.runde([[7, 9], [7, 7], falsch, falsch], kurz)
                    self.assertEqual((best, len(urteile), note), (1, 2, None))   # nur die guten Stimmen zu behalten wäre eine Auswahl

    def test_unbrauchbares_urteil_ist_kein_freifahrtschein(self):
        for falsch in ([2, "schlecht"], [2], {}):
            (_, _, note), _ = self.runde([[9, 9], [9, 9], [9, 9], falsch])
            self.assertIsNone(note)
        (_, urteile, note), _ = self.runde([[9, 9]] * 4, texte=("A", "B"), kurz=True)   # Kurzform repariert den Ausfall
        self.assertEqual((len(urteile), note), (4, 9))

    def test_reine_prosa_sperrt_echter_ausfall_nicht(self):
        def antwort(prompt, **kw):
            auto.LETZTES_MODELL[0] = modell
            if "Stil-Kritiker" in prompt:
                if ausfall:
                    raise RuntimeError("LLM nicht erreichbar")
                return "Das Skript ist schwach."
            auto.LETZTES_MODELL[0] = "judge"
            return '{"scores": [9]}'
        for modell, ausfall, soll in (("judge", False, None), ("writer", False, 9), ("judge", True, 9)):
            with self.subTest(modell=modell, ausfall=ausfall), patch.object(auto, "llm", side_effect=antwort):
                self.assertEqual(team.kritiker_runde([{"zeilen": ["A"]}], "Q", "geschichte", {})[2], soll)

    def test_vertauscht_und_gleichstand(self):
        for werte, texte, sieger in [([7, 9], "AB", 1), ([9, 7], "BA", 0), ([8, 8], "AB", 0)]:
            (best, urteile, note), wege = self.runde([werte]*4, texte=texte)
            self.assertEqual((best, len(urteile), note), (sieger, 4, max(werte)))
            self.assertEqual(wege, list(team.KRITIKER))

    def test_kurzform_eine_stimme_je_rolle_mit_quelle(self):
        def antwort(prompt, **kw):
            auto.LETZTES_MODELL[0] = "judge"
            if prompt.startswith("You are"):
                return '{"scores":[9]}'
            return '{"scores":[8,7]}' if "Belegprobe" in prompt else '{}'
        with patch.object(auto, "llm", side_effect=antwort) as aufruf:
            _, urteile, note = team.kritiker_runde([{"zeilen":["A"]}, {"zeilen":["B"]}], "Belegprobe", "geschichte", {})
        self.assertEqual((len(urteile), note, aufruf.call_count), (4, 8, 8))

    def test_fehlend_oder_nicht_unabhaengig(self):
        for modell in (None, "", "auto", "auto:smart", "writer", "Writer", "openai/writer"):
            with self.subTest(modell=modell):
                result, _ = self.runde([[10, 10]]*4, modell=modell)
                self.assertEqual(result[1:], ({}, None))
        with patch.object(auto, "llm", side_effect=RuntimeError("aus")):
            self.assertIsNone(team.kritiker_runde([{"zeilen":["A"]}], "Q", "geschichte", {})[2])
        for autor in (None, "gemini-3.5-flash-lite"):
            team.ROLLEN_LOG[:] = [{"rolle":"Autor", "model":autor}]
            result, _ = self.runde([[8, 8]]*4, modell="gemini-flash-lite-latest")
            self.assertIsNone(result[2])

    def test_stimme_grenze_ohne_rundung(self):
        for kurz in (False, True):
            for wert, frei in ((8, True), (7.99, False), (7.96, False), (True, False), (11, False)):
                with self.subTest(kurz=kurz, wert=wert):
                    (_, _, note), _ = self.runde([[wert]]*4, kurz, texte=["A"])
                    with patch.object(elevenlabs, "tts", side_effect=RuntimeError("Dienstfehler")) as tts:
                        with self.assertRaises(RuntimeError):
                            stimmen.stimme(["A"], dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True), Path.cwd(), "Test", note)
                        self.assertEqual(tts.call_count, int(frei))
        (_, _, note), _ = self.runde([[8], [8], [8], [7.9]], texte=["A"])
        self.assertLess(note, 8)
