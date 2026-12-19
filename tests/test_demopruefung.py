from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, demopruefung, kritiker_check, looks, post, serie, stimmen, team
import tryai_studio as studio
import tryai_tricks as tricks


def tabelle(*werte):
    return "| Tee | Preis pro Beutel |\n|---|---|\n" + "\n".join(f"| Test | {x} € |" for x in werte)


class Demo(unittest.TestCase):
    def setUp(self):
        def mock(obj, name, wert=None):
            return self.enterContext(patch.object(obj, name, return_value=wert))
        self.temps = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(auto, "OUT", self.temps))
        mock(tricks, "konzept", dict(titel="Fiktiv", trick="Test", prompt_schlecht="A", prompt_gut="B"))
        mock(tricks, "richter", True)
        mock(tricks, "stil_waehlen", dict(erzaehlung="Test"))
        mock(tricks, "cta_einmal")
        mock(serie, "gedaechtnis", [])
        mock(serie, "sperren", [])
        mock(looks, "aktiv", False)
        mock(kritiker_check, "konto_von")
        mock(tricks, "skript", {"zeilen": ["Alte Zeile"]})
        mock(tricks, "beats_pruefen", [])
        mock(tricks, "sprechzeit", ([(0, 1, "wort")], 3))
        mock(auto, "ass")
        mock(studio, "direktor")
        mock(studio, "pruefen", {})
        self.format = mock(studio, "format_waehlen")
        self.final = mock(team, "hook_erzwingen")
        self.antwort = mock(tricks, "ausfuehren")
        self.stimme = mock(stimmen, "stimme", ([], "demo", "test"))
        self.klassik = mock(tricks, "render")
        self.studio = mock(studio, "render")
        self.adapter = mock(post, "hochladen")
        self.api = mock(post, "api")

    def weg(self, fmt, aussage, b):
        self.format.return_value = fmt
        self.final.return_value = {"zeilen": [aussage, "Ende"], "mechanismus": "Test"}
        self.antwort.return_value = "Vorher", b
        tricks.bauen("ai-tricks", {"kanal":"Test", "akzent":"Test"}, "Test für beide Wege")

    def test_widerspruch_beide_wege(self):
        for fmt in ["neon_klassik", "studio"]:
            for aussage, antwort in [
                ("Keine Lücken mehr", "Hallo [Deine Kundennummer]"),
                ("Die Mail ist abschickbereit", "Bitte noch etwas ausfüllen."),
                ("Jetzt sortiert", tabelle("0,20", "0,15", "0,20")),
                ("Absteigend sortiert", tabelle("0,15", "0,20")),
                ("Preise sortiert", tabelle("0,15 oder 0,20", "0,15")),
            ]:
                with self.subTest(fmt=fmt, aussage=aussage), self.assertRaisesRegex(kritiker_check.HarteSperre, "Demo Szene 1"):
                    self.weg(fmt, aussage, antwort)
        for obj in [self.klassik, self.studio, self.stimme, self.adapter, self.api]:
            obj.assert_not_called()

    def test_beide_rendergrenzen_positiv(self):
        for fmt, renderer in [("neon_klassik", self.klassik), ("studio", self.studio)]:
            renderer.side_effect = StopIteration("Testadapter")
            with self.assertRaisesRegex(StopIteration, "Testadapter"):
                self.weg(fmt, "Die Kundennummer fehlt immer noch", "[Deine Kundennummer]")
            renderer.assert_called_once()

    def test_geaenderter_text_vor_neubau(self):
        self.studio.side_effect = lambda *a, **kw: self.final.return_value.update(zeilen=["Keine Lücken mehr"])
        with patch.object(tricks.kritiker_video, "umbau_schleife", side_effect=lambda o, k, neu, *a, **kw: neu([])), \
                patch.object(kritiker_check, "sperren_fuer"), self.assertRaisesRegex(kritiker_check.HarteSperre, "offene Felder"):
            self.weg("studio", "Die Kundennummer fehlt immer noch", "[Deine Kundennummer]")
        self.studio.assert_called_once()

    def test_ausnahmen(self):
        for aussage, antwort in [
            ("Die Kundennummer fehlt immer noch", "[Kundennummer]"),
            ("Keine Lücken mehr", "Kundennummer 123. Viele Grüße Max Beispiel."),
            ("Aufsteigend sortiert", tabelle("0,15", "0,20", "0,20")),
            ("Absteigend sortiert", tabelle("0,20", "0,15")),
            ("Sortieren war die Aufgabe", tabelle("0,20", "0,15", "0,20")),
            ("6 € / 40 = 0,15 €", tabelle("0,20", "0,15", "0,20")),
        ]:
            demopruefung.pruefen([aussage], antwort)

    def test_richtung_und_hinweis(self):
        for text in [["Nach Preis sortiert.", "Die günstigsten zuerst."], ["Die günstigsten zuerst"]]:
            with self.assertRaises(kritiker_check.HarteSperre):
                demopruefung.pruefen(text, tabelle("0,20", "0,15"))
            demopruefung.pruefen(text, tabelle("0,15", "0,20"))
        with self.assertRaises(kritiker_check.HarteSperre):
            demopruefung.pruefen(["Keine Lücken mehr"], "Kundennummer ergänzen")
