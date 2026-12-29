"""Try AI: Autor und Kritiker bekommen dieselbe Einstiegsvorgabe, der Kritiker kennt seinen Prüfgegenstand."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import team
import tryai_tricks as tricks

ZEILEN = ["Zwei Prompts, ein Unterschied.", "Kommentiere „PROMPT“, wenn du es ausprobierst"]


class Kritik(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(team, "HOOK_PLAN", [["ergebnis", "beleg", "geheimnis", "frage"], ["pov", "zahl"]]))
        self.enterContext(patch.object(team, "ROLLEN_LOG", [{"rolle": "Autor", "model": "writer"}]))
        self.prompts = []

        def ruf(rolle, prompt, *a, **k):
            self.prompts.append(prompt)
            team.ROLLEN_LOG.append({"rolle": rolle, "model": "judge"})
            return {"note": 8, "fixes": []}
        self.enterContext(patch.object(team, "ruf", side_effect=ruf))

    def test_autor_erfaehrt_gesperrte_typen(self):
        regel = tricks._hook_regel({"sprache": "de"})
        for teil in ("- ergebnis:", "BLOCKED for line 1 right now: pov, zahl", "digit"):
            self.assertIn(teil, regel)

    def test_kritiker_gleiche_vorgabe_und_nur_sprechertext(self):
        note, _ = tricks._skript_note({"zeilen": ZEILEN}, "writer", "ai-tricks", {"sprache": "de"})
        self.assertEqual((note, len(self.prompts)), (8, 1))
        for teil in ("blocked by code right now: pov, zahl", "keyword comment CTA", "only the spoken text", "1-10", "harsh", *ZEILEN):
            self.assertIn(teil, self.prompts[0])
        for teil in ("points", "override", "judge the words"):
            self.assertNotIn(teil, self.prompts[0])


class NurWahrheit(unittest.TestCase):
    """29.12. 19:37: Der Ehrlichkeitsprüfer meldete Schmerzpunkt, CTA-Wort und Wiederholung. Drei von vier Meldungen waren Stil."""
    def test_ohne_kanalregeln_mit_klarem_gegenstand(self):
        import auto
        gesehen = {}

        def llm(prompt, system=None, **k):
            gesehen["system"], gesehen["prompt"] = system, prompt
            auto.LETZTES_MODELL[0] = "judge"
            return '{"probleme": [{"zeile": 1, "warum": "steht in keiner Antwort"}]}'
        k = dict(prompt_schlecht="Aufgabe X", trick="Zusatz Y", prompt_gut="Aufgabe X\n\nZusatz Y")
        with patch.object(auto, "llm", side_effect=llm), patch.object(auto, "LETZTES_MODELL", [None]), \
                patch.object(team, "ROLLEN_LOG", []), patch.object(team.gehirn, "system_prompt", return_value="KANALREGELN"):
            probleme = tricks._probleme({"zeilen": ZEILEN}, k, "Antwort A", "Antwort B", "ai-tricks", {"sprache": "de"})
            self.assertEqual([p["warum"] for p in probleme], ["steht in keiner Antwort"])   # Falsches zählt weiter
            self.assertIsNone(gesehen["system"])
            for teil in ("Aufgabe X", "Zusatz Y", "Antwort A", "Antwort B", *ZEILEN, "invented results", "unsupported promises",
                         "only factual truth", "style, hook, pacing, repetition"):
                self.assertIn(teil, gesehen["prompt"])
            tricks._ruf("Autor", "p", "ai-tricks", {}, key="probleme")
            self.assertEqual(gesehen["system"], "KANALREGELN")   # die anderen Rollen behalten sie
