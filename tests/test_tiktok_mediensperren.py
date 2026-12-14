"""Fehlerproben aus den Slots vom 14.12. ohne Upload und Netz."""

import pathlib
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
import kritiker_check
import medien
import remotion_echoes
import stimmen
import team
import tryai_tricks


class MedienSperren(unittest.TestCase):
    def test_lizenz_braucht_freien_eintrag(self):
        lizenz = lambda wert: medien._lizenz({"LicenseShortName": {"value": wert}})
        self.assertEqual(lizenz("CC BY-SA 4.0")[0], "nennung")
        self.assertEqual(lizenz("Public domain")[0], "frei")
        for wert in ("", "Not public domain", "CC BY-NC 4.0", "PDF"):
            self.assertIsNone(lizenz(wert)[0], wert)

    def test_suchtreffer_muessen_zum_fall_passen(self):
        relevant = {"titel": "Halifax Explosion aftermath", "beschreibung": "", "url": "a"}
        fremd = {"titel": "Halifax modern bus", "beschreibung": "", "url": "b"}
        self.assertTrue(team.bildbezug(relevant, "Halifax Explosion"))
        self.assertFalse(team.bildbezug(fremd, "Halifax Explosion"))

    def test_datei_bleibt_beim_neuen_thumbnail_dieselbe(self):
        dateien = [
            {"titel": "File:Halifax ruin.jpg", "url": "a", "sha1": "abc"},
            {"titel": "File:Halifax ruin larger.jpg", "url": "b", "sha1": "abc"},
            {"titel": "File:Different photo.jpg", "url": "c", "sha1": "def"},
        ]
        self.assertEqual(team.einmalige_bilder(dateien), dateien[::2])

    def test_nur_doppelte_cta_entfernen_und_beat_synchon_halten(self):
        zeilen = ["Ein Hook", "Vergleich", "Kommentiere TEST, wenn du es probierst.",
                  "Kommentiere TEST, wenn du das probierst."]
        skript = {"zeilen": zeilen, "beats": ["hook", "vergleich", "cta-alt", "cta"]}
        tryai_tricks.cta_einmal(skript)
        self.assertEqual(skript["zeilen"], zeilen[:2] + zeilen[-1:])
        self.assertEqual(skript["beats"], ["hook", "vergleich", "cta"])

    def test_51_6_sekunden_an_gemessener_sprachspur_kuerzen(self):
        cfg = {"laenge": [20, 45]}
        woerter = [(0.1, 0.5, "Start"), (50.0, 50.4, "Schluss")]
        with self.assertRaisesRegex(kritiker_check.HarteSperre, "51.6"):
            kritiker_check.laenge_pruefen(woerter[-1][1] + 1.2, cfg)
        with tempfile.TemporaryDirectory() as pfad:
            ordner = pathlib.Path(pfad)
            stimme = ordner / "voice.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=200:duration=50.55",
                            str(stimme)], check=True)
            neu, dauer = tryai_tricks.sprechzeit(woerter, cfg, ordner)
            self.assertLessEqual(dauer, 45)
            self.assertGreaterEqual(dauer, 44)
            self.assertLess(tryai_tricks.audiodauer(stimme), dauer)
            self.assertLess(neu[-1][1], 44)
            self.assertEqual([x[2] for x in neu], [x[2] for x in woerter])

    def test_starke_ueberlaenge_bleibt_gesperrt(self):
        with tempfile.TemporaryDirectory() as pfad:
            ordner = pathlib.Path(pfad)
            with self.assertRaisesRegex(kritiker_check.HarteSperre, "65.2"):
                tryai_tricks.sprechzeit([(0.0, 64.0, "Ende")], {"laenge": [20, 45]}, ordner)

    def test_schnitt_zahlt_nur_sichtbare_einzelne_archivbilder(self):
        metadaten = {"echt": {"asset-a", "asset-b", "asset-c"},
                     "schnitte": [("asset-a", 0, 1.6), ("asset-b", 2, 4), ("asset-b", 4, 6), ("asset-c", 7, 9)]}
        grenzen = [0, 1.6, 4, 7, 9]
        with self.assertRaisesRegex(kritiker_check.HarteSperre, "nur 1 verschiedene"):
            remotion_echoes.archiv_sperre(metadaten, grenzen, 2)
        metadaten["schnitte"].append(("asset-c", 6, 7))
        remotion_echoes.archiv_sperre(metadaten, grenzen, 2)

    def test_gemini_tts_limit_nicht_wiederholen(self):
        for code in (402, 413, 429):
            with self.subTest(code=code), patch.object(stimmen, "_env", return_value="offline-test"), \
                    patch.object(stimmen, "gemini_tts_modell", return_value="tts-test"), \
                    patch.object(stimmen.time, "sleep") as pause, \
                    patch.object(stimmen.urllib.request, "urlopen",
                                 side_effect=urllib.error.HTTPError("offline.invalid", code, "", {}, None)) as aufruf:
                with self.assertRaises(urllib.error.HTTPError):
                    stimmen.gemini_zeile("Ein Test.", "test", pathlib.Path("leer.wav"))
                self.assertEqual(aufruf.call_count, 1)
                self.assertLessEqual(aufruf.call_args.kwargs["timeout"], stimmen.TTS_BUDGET_S)
                pause.assert_not_called()


if __name__ == "__main__":
    unittest.main()
