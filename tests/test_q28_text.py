"""Endtext, keine Wiederbewertung derselben Fassung, keine echte Stimme."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, elevenlabs, kritiker_check, looks, serie, stimmen, team, tryai_studio
import tryai_tricks as tricks
from test_q28_trick import A, B, TRICK, idee

TEXT = ["Wann ist die Pause?", "Du willst Mathe lernen und danach noch deine englischen Wörter üben.",
        "Wie passt beides in die Zeit, die du heute hast?",
        "Die erste Antwort nennt zwar die Pause, sagt aber nicht wann.",
        TRICK, "Jetzt zeigt dir die Tabelle die Uhrzeit für jeden einzelnen Schritt.",
        "Die Pause liegt zwischen Mathe und Englisch.", "Kommentiere PLAN"]


class Text(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for obj, key, val in [(auto, "OUT", self.root), (team, "ROLLEN_LOG", []),
                              (team, "HOOK_PLAN", [["frage"], []])]:
            self.enterContext(patch.object(obj, key, val))
        for obj, key, val in [(serie, "gedaechtnis", []), (looks, "aktiv", False),
                              (tricks, "konzept", idee()), (tricks, "ausfuehren", (A, B)),
                              (tricks, "richter", True), (tryai_studio, "format_waehlen", "studio")]:
            self.enterContext(patch.object(obj, key, return_value=val))
        self.enterContext(patch.dict(auto.NICHEN["ai-tricks"], noten_sperre_aktiv=True))
        self.texte = [TEXT]
        self.noten = [9]
        self.kritik, self.belege = [], []
        self.probleme = [{"probleme":[]}]
        self.enterContext(patch.object(team, "ruf", side_effect=self.modell))
        self.tts = self.enterContext(patch.object(elevenlabs, "tts", side_effect=RuntimeError("Dienstfehler")))

    def modell(self, rolle, prompt, *args, **kw):
        team.ROLLEN_LOG.append({"rolle": rolle, "model": rolle})
        if rolle == "Autor":
            return {"zeilen": list(self.texte.pop(0)), "beats":[]}
        if rolle == "Kritiker":
            self.kritik.append(prompt)
            return {"note": self.noten.pop(0), "fixes":["Einstieg präzisieren"]}
        if rolle == "Ehrlichkeits-Pruefer":
            self.belege.append(prompt)
            return self.probleme.pop(0)
        self.fail(rolle)

    def lauf(self):
        tricks.bauen("ai-tricks", auto.NICHEN["ai-tricks"], "Lernplan mit Pausen")

    def test_keine_neue_chance_fuer_kopie(self):
        self.texte = [TEXT, TEXT.copy()]
        self.noten = [7, 9]
        with self.assertRaisesRegex(RuntimeError, "Skript-Note"):
            self.lauf()
        self.assertEqual(len(self.kritik), 1)
        self.tts.assert_not_called()

    def test_verbesserung_und_nachweis(self):
        neu = ["Wo steht die Uhrzeit?", *TEXT[1:]]
        self.texte = [TEXT, neu]
        self.noten = [6, 8]
        with self.assertRaisesRegex(RuntimeError, "Dienstfehler"):
            self.lauf()
        self.assertEqual(self.tts.call_args.args[0], neu)
        self.assertEqual((len(self.kritik), len(self.belege)), (2, 1))
        self.assertIn(neu[0], self.kritik[-1])
        self.assertIn(neu[0], self.belege[-1])

    def test_auch_ersatzfassung_braucht_beleg(self):
        self.texte = [TEXT, ["Neue Aussage?", *TEXT[1:]]]
        self.noten = [9, 9]
        self.probleme = [{"probleme":[{"zeile":0,"warum":"unbelegt"}]}]*2
        with self.assertRaises(kritiker_check.HarteSperre):
            self.lauf()
        self.assertEqual(len(self.belege), 2)
        self.tts.assert_not_called()

    def test_mutation_nach_beleg(self):
        self.noten = [9, 7.99]
        self.probleme *= 2
        def aendern(d, *args):
            d["zeilen"][0] = "Wann endet Mathe?"
            d["mechanismus"] = "frage"
            return d
        with patch.object(team, "hook_erzwingen", side_effect=aendern), self.assertRaisesRegex(RuntimeError, "Skript-Note"):
            self.lauf()
        self.assertEqual((len(self.kritik), len(self.belege)), (2, 2))
        for aufruf in (self.kritik, self.belege):
            self.assertIn("Wann endet Mathe?", aufruf[-1])
        self.tts.assert_not_called()

    def test_unbelegte_freigabe(self):
        self.probleme = [{}]
        with self.assertRaises(kritiker_check.HarteSperre):
            self.lauf()
        self.tts.assert_not_called()

    def test_aktueller_autor_und_frueherer_autor_zaehlen_nicht(self):
        for name in ("redaktion", "writer", None, "auto"):
            with self.subTest(name=name):
                def urteilen(*a, **k):
                    team.ROLLEN_LOG.append({"rolle":"Kritiker","model":name})
                    return {"note":9}
                team.ROLLEN_LOG[:] = [{"rolle":"Autor","model":"redaktion"}]
                with patch.object(tricks, "_ruf", side_effect=urteilen):
                    self.assertIsNone(tricks._skript_note({"zeilen":TEXT}, "writer", "ai-tricks", {})[0])

    def test_stimme_entscheidungen(self):
        cfg = auto.NICHEN["ai-tricks"]
        for note, profil, fehler, grund, anzahl in [
            (None, True, "", "skript_note_fehlt", 0), (7.99, True, "", "skript_note_unter_8", 0),
            (float("nan"), True, "", "skript_note_fehlt", 0), (8, False, "", "stimmprofil_fehlt", 0),
            (8, True, "Tageslimit 12345", "tageslimit", 1), (8, True, "Kontingent knapp 12345", "reserve", 1),
            (8, True, "Timeout 12345", "elevenlabs_fehler", 1)]:
            with self.subTest(grund=grund), patch.object(stimmen, "sprechfassung", side_effect=AssertionError):
                self.tts.reset_mock()
                self.tts.side_effect = RuntimeError(fehler)
                with self.assertRaises(RuntimeError) as err:
                    stimmen.stimme(TEXT, cfg if profil else dict(cfg, elevenlabs={}), self.root, "Test", note)
                self.assertNotIn("12345", str(err.exception))
                self.assertEqual(stimmen.LETZTE_INFO.get("sperrgrund"), grund)
                self.assertEqual(self.tts.call_count, anzahl)
