import pathlib
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))

import tryai_tricks

BASIS = "Fass zusammen: Eva hat 5 Bücher gekauft und 2 davon verschenkt."
TRICK = "Nenne in drei Stichpunkten die vorhandenen Zahlen."


def konzept_daten(**updates):
    return {
        "titel": "Zahlen im Überblick",
        "prompt_schlecht": BASIS,
        "prompt_gut": "Fasse den Text in drei Stichpunkten zusammen.",
        "trick": TRICK,
        "schritte": [],
        "hook": ["Drei Zahlen", "Ein Blick"],
        **updates,
    }


class GleicheEingabe(unittest.TestCase):
    def test_der_echte_zweite_aufruf_behaelt_dieselbe_aufgabe(self):
        with patch.object(tryai_tricks, "_ruf", return_value=konzept_daten()):
            konzept = tryai_tricks.konzept("Zusammenfassung", "ai-tricks", {"sprache": "de"})
        with patch.object(tryai_tricks.auto, "llm", side_effect=["Vorher", "Nachher"]) as antworten:
            self.assertEqual(tryai_tricks.ausfuehren(konzept), ("Vorher", "Nachher"))
        prompts = [aufruf.args[0] for aufruf in antworten.call_args_list]
        self.assertEqual(prompts, [BASIS, f"{BASIS}\n\n{TRICK}"])

    def test_neuer_vertrag_benoetigt_keinen_zweiten_modellprompt(self):
        antwort = konzept_daten()
        del antwort["prompt_gut"]
        with patch.object(tryai_tricks, "_ruf", return_value=antwort):
            konzept = tryai_tricks.konzept("Zusammenfassung", "ai-tricks", {"sprache": "de"})
        self.assertEqual(konzept["prompt_gut"], f"{BASIS}\n\n{TRICK}")

    def test_leere_und_zu_lange_zusaetze_bleiben_ungueltig(self):
        for trick in ("   ", "Prüfe. " * 40):
            with self.subTest(trick=trick), patch.object(
                tryai_tricks, "_ruf", return_value=konzept_daten(trick=trick)
            ):
                with self.assertRaisesRegex(RuntimeError, "kein brauchbares Trick-Konzept"):
                    tryai_tricks.konzept("Zusammenfassung", "ai-tricks", {"sprache": "de"})


if __name__ == "__main__":
    unittest.main()
