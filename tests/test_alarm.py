from test_termine import TAG, PLAN, ereignis, gf, termine
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path

class Alarm(TestCase):
    def pruefen(self, events):
        with patch.object(gf, "_tag", side_effect=lambda d: events if d == TAG else []), patch.object(
                gf, "kalibrierung_stand", return_value="Probe"), patch.object(gf, "log") as log, patch.object(gf, "_push") as push:
            text, alarms = gf.ueberwachung(TAG, pushen=False)
            push.assert_not_called()
            return text, alarms, log.call_args.kwargs

    def test_leer_und_ohne_dispatch(self):
        for events in [[], [dict(ereignis="fehler")]*5]:
            text, alarms, daten = self.pruefen(events)
            self.assertIn("Datenlücke", text)
            self.assertFalse(alarms)
            self.assertTrue(daten["datenluecke"])
            self.assertIsNone(daten["termine"]["ausfallquote"])
            if not events:
                self.assertIsNone(daten["anteil_ausgelassen"])
                self.assertNotIn("%", text)

    def test_grenze(self):
        for n in [3,4]:
            z = [ereignis(i, None if i<n or i==6 else "gepostet") for i in range(8)]
            _, alarms, daten = self.pruefen(z+z)
            self.assertEqual(len(alarms),int(n==4))
            self.assertEqual(daten["termine"]["ausfallquote"],n/7)
            self.assertEqual(daten["termine"]["versuche"],8)
            self.assertFalse(daten["datenluecke"])
        with patch.object(termine,"tagesplan",return_value=dict(list(PLAN.items())[:2])):
            self.assertFalse(self.pruefen([ereignis(0),ereignis(1,"gepostet")])[1])

    def test_wiederholung(self):
        z=[ereignis(0),ereignis(0,nr=2),ereignis(0,"gepostet",3)]
        b=termine.bilanz(PLAN,z+z)
        self.assertEqual((b["versuche"],b["regulaer"]["gemeldet"],b["regulaer"]["öffentlich bestätigt"]),(3,1,0))

    def test_workflow_aktiv(self):
        root=Path(__file__).resolve().parents[1]
        diff=(root/"docs/dispatch.diff").read_text(encoding="utf-8")
        self.assertIn("geplant={t.isoformat()}",diff)
        self.assertIn("GF_GEPLANT: "+chr(36)+"{{ github.event.inputs.geplant }}",diff)
        self.assertIn("GF_GEPLANT: "+chr(36)+"{{ github.event.inputs.geplant }}",(root/".github/workflows/geschaeftsfuehrer.yml").read_text(encoding="utf-8"))
        self.assertIn("geplant={t.isoformat()}",(root/".github/workflows/takt.yml").read_text(encoding="utf-8"))
