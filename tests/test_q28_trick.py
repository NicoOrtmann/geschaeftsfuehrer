"""Synthetische Experimente. Nur über tools/gf_offline.py q28_trick."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, demopruefung, kritiker_check, serie, tryai_tricks as tricks

AUFGABE = "Plane heute 45 Minuten ab 17 Uhr für Mathe und Englisch mit Pause."
TRICK = "Zeige Start und Ende jedes Schritts in einer kurzen Tabelle."
A = ("Beginne um 17 Uhr mit den Matheaufgaben und rechne die ersten Beispiele in Ruhe durch. "
     "Nimm dir danach eine Pause und wiederhole deine englischen Wörter. "
     "Höre um Viertel vor sechs auf und packe dann die Bücher wieder ein.")
B = ("| Von | Bis | Aufgabe |\n|---|---|---|\n| 17:00 | 17:20 | Mathe |\n"
     "| 17:20 | 17:25 | Pause |\n| 17:25 | 17:45 | Englisch |")
OK = dict(beide_erledigt=True, b_klar_besser=True, grund="Zeitfenster für jedes Fach und die Pause.")
CFG = {"sprache": "de"}


def idee(**extras):
    return dict(titel="Lernzeit", hook=["Wann ist", "die Pause?"], prompt_schlecht=AUFGABE,
                prompt_gut="Fremde Aufgabe", trick=TRICK) | extras


class Experiment(unittest.TestCase):
    def setUp(self):
        self.assertTrue(getattr(sys, "offline_guard", False))
        for modul in (tricks, demopruefung):
            self.assertEqual(Path(modul.__file__).resolve().parent, ROOT / "gf")
        self.enterContext(patch.object(serie, "gedaechtnis", return_value=[]))
        self.enterContext(patch.object(tricks, "stil_waehlen", return_value={"erzaehlung": "klassisch"}))
        self.skript = self.enterContext(patch.object(tricks, "skript", side_effect=StopIteration("Autor erreicht")))
        self.antworten = self.enterContext(patch.object(auto, "llm", side_effect=[A, B] * 3))
        self.rollen = self.enterContext(patch.object(tricks, "_ruf"))

    def bauen(self):
        tricks.bauen("ai-tricks", CFG, "Lernplan mit Pausen")

    def test_nachweis_mit_identischer_aufgabe(self):
        self.rollen.side_effect = [idee(), OK]
        with self.assertRaisesRegex(StopIteration, "Autor erreicht"):
            self.bauen()
        self.assertEqual([x.args[0] for x in self.antworten.call_args_list], [AUFGABE, AUFGABE + "\n\n" + TRICK])
        self.assertEqual([x.args[0] for x in self.rollen.call_args_list], ["Ideen-Chef", "Experiment-Richter"])
        self.assertEqual(self.skript.call_args.args[1:3], (A, B))

    def test_gleichstand_schlechter_oder_ohne_nachweis(self):
        for urteil in (dict(OK, b_klar_besser=False, grund="Gleichstand"),
                       dict(OK, b_klar_besser=False, grund="A passt besser"),
                       dict(OK, beide_erledigt=False), {}, {"b_klar_besser": True},
                       dict(OK, b_klar_besser="false"), dict(OK, beide_erledigt="nein"),
                       dict(OK, b_klar_besser=1), dict(OK, beide_erledigt=["ja"])):
            with self.subTest(urteil=urteil):
                self.rollen.return_value = urteil
                self.assertFalse(tricks.richter(idee(prompt_gut=AUFGABE + "\n\n" + TRICK), A, B, "ai-tricks", CFG))

    def test_format_allein_und_unsichtbare_aenderung(self):
        for a, b in ((A, "**" + A.upper().replace(" ", "**\n**") + "**"),
                     (A * 6 + " Nur A.", A * 6 + B * 20)):
            with self.subTest(laenge=len(b)):
                self.rollen.return_value = OK
                self.assertFalse(tricks.richter(idee(prompt_gut=AUFGABE + "\n\n" + TRICK), a, b, "ai-tricks", CFG))
        self.rollen.assert_not_called()

    def test_drei_zu_kurze_basisantworten_sparen_alle_zweitaufrufe(self):
        self.rollen.side_effect = [idee(trick=f"Variante {i}. " + TRICK) for i in range(3)]
        self.antworten.side_effect = ["x" * 199] * 6
        with self.assertRaisesRegex(RuntimeError, "kein Trick-Experiment"):
            self.bauen()
        self.assertEqual([x.args[0] for x in self.antworten.call_args_list], [AUFGABE] * 3)
        self.assertEqual([x.args[0] for x in self.rollen.call_args_list], ["Ideen-Chef"] * 3)
        self.skript.assert_not_called()

    def test_kein_gewinner_nach_drei_unterschiedlichen_vergleichen(self):
        self.rollen.side_effect = [
            idee(), dict(OK, b_klar_besser=False, grund="Gleichstand"),
            idee(trick="Fasse dich kurz."), dict(OK, b_klar_besser=False, grund="A passt besser"),
            idee(trick="Plane getrennte Zeitfenster."), dict(OK, b_klar_besser="false")]
        with self.assertRaisesRegex(RuntimeError, "kein Trick-Experiment"):
            self.bauen()
        self.assertEqual(self.antworten.call_count, 6)
        self.skript.assert_not_called()

    def test_dubletten_verdraengen_keine_andere_idee(self):
        neu = "Trenne die beiden Fächer und die Pause mit eigenen Zeitfenstern."
        kandidaten = iter([idee(), idee(), idee(trick=TRICK.replace(" ", "   ")), idee(trick=neu)])
        self.rollen.side_effect = lambda rolle, prompt, *a, **kw: (
            next(kandidaten) if rolle == "Ideen-Chef" else dict(OK, b_klar_besser=neu in prompt))
        with self.assertRaisesRegex(StopIteration, "Autor erreicht"):
            self.bauen()
        self.assertEqual(self.skript.call_args.args[0]["trick"], neu)
        self.assertEqual(self.antworten.call_count, 4)
        self.assertEqual(self.rollen.call_count, 6)

    def test_unbrauchbare_konzepte_vor_ausfuehrung(self):
        kandidaten = iter([idee(titel=None), idee(prompt_schlecht="Lies meine Datei."), idee()])
        self.rollen.side_effect = lambda rolle, *a, **kw: next(kandidaten) if rolle == "Ideen-Chef" else OK
        with self.assertRaisesRegex(StopIteration, "Autor erreicht"):
            self.bauen()
        self.assertEqual(self.rollen.call_count, 4)
        self.assertNotEqual(self.rollen.call_args_list[1].args[1], self.rollen.call_args_list[2].args[1])
        self.assertEqual(self.antworten.call_count, 2)

    def test_fertigmeldung_mit_leerem_feld(self):
        for text in ("Kundennummer: []", "Kundennummer: {}", "Kundennummer:\n\nViele Grüße"):
            with self.subTest(text=text), self.assertRaisesRegex(kritiker_check.HarteSperre, "offene Felder"):
                demopruefung.pruefen(["Keine Lücken mehr."], text)
        for text in ("Kundennummer: 123\nViele Grüße", "Kundennummer:\n123\nViele Grüße"):
            demopruefung.pruefen(["Keine Lücken mehr."], text)

    def test_sichtbarkeit_untergrenzen_und_leerantwort(self):
        self.assertTrue(tricks.demo_sichtbar(A[:200], B[:60])[0])
        self.assertFalse(tricks.demo_sichtbar(A[:200], B[:59])[0])
        self.antworten.side_effect = [None]
        self.assertEqual(tricks.ausfuehren(idee(prompt_gut=AUFGABE + "\n\n" + TRICK), fuer_video=True), ("", ""))
        self.antworten.assert_called_once()
