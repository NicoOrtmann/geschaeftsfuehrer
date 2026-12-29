"""Gegenproben aus dem unabhängigen Review. Alle Zustände nur in temporären Ordnern."""
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import gf, kritiker_check, post, team
import test_q28_echoes as echo
import test_q28_bildtext as bild


class Review(unittest.TestCase):
    def test_identische_ersatzfassung_erhaelt_kein_zweites_urteil(self):
        fall = echo.Endfassung("test_vorhandene_belegte_zeile_rettet_den_termin")
        self.addCleanup(fall.doCleanups)
        fall.setUp()
        fall.hook_neu = echo.ZEILEN[0]
        fall.fakten = [(False, [{"zeile":0,"art":"falsch"}]), (True, [])]
        with self.assertRaises(kritiker_check.HarteSperre):
            fall.binden("Why did ghosts sink the fleet?", [echo.ZEILEN[0]])
        self.assertEqual(len(fall.geprueft), 1)

    def test_keine_neue_behauptung_im_bild(self):
        for szene in [dict(art="titel", zeile1="100% kostenlos"), dict(art="liste", punkte=["100% kostenlos","Express"]),
                      dict(art="dialog", a="100% kostenlos", b="Wirklich?"),
                      dict(art="klick", frage="Preis?", knopf="Jetzt", ergebnis="100% kostenlos")]:
            with self.subTest(art=szene["art"]):
                plan = bild.plan([{}, szene, {"art":"vorher_nachher"}])
                self.assertNotIn("100% kostenlos", str(plan))
                self.assertIn(bild.ZEILEN[1], str(plan["szenen"][1]))

    def test_bildaussage_darf_keine_verneinung_verlieren(self):
        for satz, szene in [
            ("Das ist nicht 100% kostenlos.", dict(art="liste", punkte=["100% kostenlos", "Pause"])),
            ("Das ist nicht 100% kostenlos.", dict(art="dialog", a="100% kostenlos", b="Pause")),
            ("Das ist nicht immer kostenlos.", dict(art="wort", worte=["immer", "kostenlos"])),
            ("Du sparst keine 12 Minuten.", dict(art="zahl", wert=12, einheit="Minuten")),
            ("You do not save 12 minutes.", dict(art="zahl", wert=12, einheit="minutes")),
        ]:
            with self.subTest(satz=satz, art=szene["art"]):
                zeilen = [bild.ZEILEN[0], satz, *bild.ZEILEN[2:]]
                plan = bild.studio.pruefen({"szenen": [{}, szene, {"art":"vorher_nachher"}]},
                                            "editorial_karussell", bild.K, satz, "Pause", {"zeilen":zeilen})
                z = plan["szenen"][1]
                self.assertEqual(z["art"], "titel")
                self.assertEqual((z["zeile1"] + " " + z["zeile2"]).strip(), satz)

    def test_vollstaendige_kurze_listenpunkte_bleiben(self):
        punkte = ["Plan prüfen", "Pause einfügen"]
        szene = dict(art="liste", punkte=punkte)
        z = bild.plan([{}, szene, {"art":"vorher_nachher"}], prompt="\n".join(punkte))["szenen"][1]
        self.assertEqual((z["art"], z["punkte"]), ("liste", punkte))

    def test_konkurrenz_zwischen_lesen_und_ersetzen(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(post, "POSTED", root/"posted.json"))
        marker = {"termin_id":"probe", "status_s1":"upload_laeuft"}
        lesen = gf._marker
        def konkurrieren():
            bestand = lesen()
            with patch.object(gf, "_marker", side_effect=lesen), self.assertRaises(RuntimeError):
                gf._posted_setzen("zweiter", marker)
            return bestand
        with patch.object(gf, "_marker", side_effect=konkurrieren):
            gf._posted_setzen("erster", marker)
        self.assertEqual(lesen(), {"erster":marker})
        gf._posted_setzen("anderer", dict(marker, termin_id="neu"))
        self.assertEqual(len(lesen()), 2)

    def test_abbruch_gibt_schreibsperre_frei(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(post, "POSTED", root/"posted.json"))
        with patch.object(gf, "_marker", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            gf._posted_setzen("probe", {"termin_id":"probe"})
        gf._posted_setzen("probe", {"termin_id":"probe"})
        self.assertIn("probe", gf._marker())
