"""Synthetische Minimalpaare. Eine Wortmenge sagt nichts über Reihenfolge und Ursache."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import kritiker_check, team, tryai_tricks, wochenbrief
from datetime import date
from tempfile import TemporaryDirectory

SATZ = "Captain Ada rescued 12 sailors in Dover before the storm in 1909."
TEXT = SATZ + " A museum in London opened in 1920."


class Beleg(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(team, "QUELL_TITEL", "Rescue"))
        self.pruefer = self.enterContext(patch.object(team, "beleg_pruefer", return_value={"belegt":False, "zitate":[]}))

    def pruefe(self, zeile):
        return team.hook_belegen({"zeilen":[zeile]}, TEXT, "geschichte", {}, runden=0)

    def test_wortgleich_ohne_extramodell(self):
        self.assertEqual(self.pruefe(SATZ)["zeilen"], [SATZ])
        self.pruefer.assert_not_called()

    def test_kein_worttreffer_als_freigabe(self):
        for falsch in ("Captain Ben rescued 12 sailors in Dover.",
                       "Captain Ada rescued 12 sailors in London.",
                       "Captain Ada rescued 12 sailors in 1920.",
                       "Captain Ada rescued 13 sailors in Dover.",
                       "Captain Ada rescued 12 sailors after the storm.",
                       "Captain Ada rescued 12 sailors because of the storm.",
                       "Why did 12 sailors rescue Captain Ada in Dover?"):
            with self.subTest(falsch=falsch), self.assertRaises(kritiker_check.HarteSperre):
                self.pruefe(falsch)

    def test_zulaessige_umstellung_nur_mit_woertlicher_stelle(self):
        frage = "Did Captain Ada rescue 12 sailors before the storm?"
        self.pruefer.return_value = {"belegt":True, "zitate":["Captain Ada rescued 12 sailors before a tornado."]}
        with self.assertRaises(kritiker_check.HarteSperre):
            self.pruefe(frage)
        self.pruefer.return_value = {"belegt":True, "zitate":[SATZ]}
        self.assertEqual(self.pruefe(frage)["hook_zeile_beleg"], [SATZ])

    def test_probleme_mit_unlesbarem_befund(self):
        for p in ("", " ", {"art":"ungenau oder falsch", "zeile":1}):
            with self.subTest(p=p), patch.object(team, "ruf", return_value={"probleme":[p]}):
                self.assertFalse(team.faktenpruefer({"zeilen":[SATZ]}, TEXT, "geschichte", {})[0])

    def test_widerspruch_in_zwei_abschnitten(self):
        with TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "01 Inbox/Muse/Recherche"
            pfad.mkdir(parents=True)
            tag = date(2026, 12, 28).isoformat()
            datei = pfad / f"{tag} Hype-Recherche.md"
            for text in ("", "## Hook-Muster der Woche\nMuster Echoes: frage\n"
                          "## Hook-Muster der Woche\nMuster Echoes: zahl"):
                datei.write_text(text, encoding="utf-8")
                self.assertEqual(wochenbrief.lesen(Path(tmp), tag, "geschichte"), {})

    def test_kein_gleicher_sichtbarer_anfang(self):
        prefix = "Hier ist dein Lernplan für Mathematik und Englisch. " * 3
        a = prefix + "Lerne nun selbstständig. " * 15
        b = "**" + prefix + "**" + "17 Uhr | Lesen | Vokabeln üben | " * 13
        with patch.object(tryai_tricks, "_ruf", return_value={"beide_erledigt":True, "b_klar_besser":True}) as r:
            self.assertFalse(tryai_tricks.richter({"prompt_schlecht":"A", "prompt_gut":"AB"}, a, b, "ai-tricks", {}))
            r.assert_not_called()
