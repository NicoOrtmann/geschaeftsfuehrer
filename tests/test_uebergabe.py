"""Neuer Vertrag mit aktiver Tonsperre und vollständigem Tagesplan."""
import json
import unittest
from unittest.mock import patch
import test_stimme as ton
import test_termine as tag


class Uebergabe(unittest.TestCase):
    def test_marker_ton_und_tagesbilanz(self):
        fixture = ton.Ton("test_nur_testadapter")
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()

        def simuliert(video):
            self.assertEqual(video, fixture.video)
            daten = json.loads(ton.post.POSTED.read_text(encoding="utf-8"))
            self.assertEqual([v["status_s1"] for v in daten.values()], ["upload_laeuft"])
            return "lokal"

        fixture.upload.side_effect = simuliert
        fixture.schreibe(ausweichstimme="skript_note_unter_8")
        self.assertIn("gesperrt", ton.gf.poste("geschichte", fixture.o))
        fixture.upload.assert_not_called()
        fixture.schreibe(ausweichstimme=None)
        meldung = ton.gf.poste("geschichte", fixture.o)
        self.assertTrue(meldung.startswith("gepostet"))
        fixture.upload.assert_called_once()
        fixture.api.assert_called_once()
        events = [tag.ereignis(0), tag.ereignis(0, nr=2), tag.ereignis(0, meldung, 3)]
        events.extend(tag.ereignis(i) for i in range(1, 8))
        b = tag.termine.bilanz(tag.PLAN, events)
        self.assertEqual(b["regulaer"], {"Fehler": 6, "gemeldet": 1})
        self.assertEqual(b["reserve"], {"Fehler": 1})
        self.assertEqual(b["versuche"], 10)
        self.assertEqual(b["ausfallquote"], 6/7)
        with patch.object(ton.gf, "_tag", side_effect=lambda d: events if d == tag.TAG else []), \
             patch.object(ton.gf, "kalibrierung_stand", return_value="Probe"), \
             patch.object(ton.gf, "_push", side_effect=AssertionError):
            text, alarme = ton.gf.ueberwachung(tag.TAG, pushen=False)
            self.assertIn("Reguläre Ausfälle 86%", text)
            self.assertEqual(len(alarme), 1)
