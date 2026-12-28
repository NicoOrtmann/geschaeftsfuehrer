"""Termin und Medienbindung mit synthetischen Testdaten im gesperrten Runner."""
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, gf, kritiker_check, post, team, tonabnahme

TAG, KANAL = "2026-12-28", "ai-tricks"


class Termin(unittest.TestCase):
    def setUp(self):
        self.assertTrue(getattr(sys, "offline_guard", False))
        self.assertEqual(Path(gf.__file__).resolve(), ROOT / "gf" / "gf.py")
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "1", "GF_GEPLANT": TAG + "T10:37:00+01:00",
                                                "GITHUB_RUN_ID": "probe", "GITHUB_RUN_ATTEMPT": "1"}))
        for obj, felder in [(gf, dict(ROOT=self.root, LOG=self.root/"log", HEUTE=TAG, CI=True,
                                    PLAN=self.root/"plan.json", VAULT=self.root)),
                            (auto, dict(OUT=self.root/"out", STATE=self.root/"state.json", NICHEN={KANAL: {}})),
                            (post, dict(POSTED=self.root/"posted.json"))]:
            self.enterContext(patch.multiple(obj, **felder))
        (self.root/"konten.json").write_text(json.dumps(
            {"test": dict(aktiv=True, nischen=[KANAL], accountId="test", max_pro_tag=4)}))
        self.lernen = Mock()
        self.enterContext(patch.dict(sys.modules, {"lernen": types.SimpleNamespace(main=self.lernen)}))
        self.enterContext(patch("time.sleep", side_effect=AssertionError("kein Warten")))

        def mock(obj, name, wert=None):
            return self.enterContext(patch.object(obj, name, return_value=wert))

        mock(gf.traceback, "print_exc")
        mock(gf, "_archivieren")
        mock(gf, "serie_sperre", (None, "probe"))
        mock(kritiker_check, "letzte_posts", [])
        mock(kritiker_check, "harte_sperren", (None, "probe"))
        self.ton = mock(tonabnahme, "automatisch", b"test")
        self.sync = mock(gf, "zustand_sichern")
        self.upload = mock(post, "hochladen", "lokal")
        self.api = mock(post, "api", (201, {"post": {"_id": "test", "status": "publishing"}}))
        self.tid = gf.laufdaten(KANAL, 1)["termin_id"]
        self.a = self.ordner("Mathe")
        self.b = self.ordner("Reise")
        self.bau = mock(team, "bauen", ("Mathe", {"ok": True, "ordner": str(self.a)}, False))

    def ordner(self, titel):
        p = auto.OUT / KANAL / titel
        p.mkdir(parents=True)
        (p/"script.json").write_text(json.dumps(dict(titel=titel, thema="Probe " + titel, zeilen=[titel])))
        (p/"caption.txt").write_text("Probe")
        return p

    def marker(self):
        return json.loads(post.POSTED.read_text()) if post.POSTED.exists() else {}

    def test_gemeldet_keine_neue_produktion_auch_bei_anderem_lauf(self):
        gf.produziere(KANAL)
        self.assertTrue(gf._tag(TAG)[-1]["post"].startswith("gepostet"))
        os.environ["GITHUB_RUN_ID"] = "zweiter-lauf"
        gf.produziere(KANAL)
        self.assertEqual((self.lernen.call_count, self.bau.call_count, self.api.call_count), (1, 1, 1))
        self.assertEqual(next(iter(self.marker().values()))["termin_id"], self.tid)
        self.assertEqual(gf.termine.bilanz(gf.termine.tagesplan(TAG), gf._tag(TAG))["regulaer"]["gemeldet"], 1)

    def test_anderer_ordner_andere_aufgabe_gleicher_termin(self):
        self.assertTrue(gf.poste(KANAL, self.a).startswith("gepostet"))
        self.assertIn("Duplikat", gf.poste(KANAL, self.b))
        self.assertEqual((self.upload.call_count, self.api.call_count), (1, 1))
        os.environ["GF_GEPLANT"] = TAG + "T13:37:00+01:00"
        self.assertTrue(gf.poste(KANAL, self.b).startswith("gepostet"))
        self.assertEqual(self.api.call_count, 2)

    def test_abbruch_zwischen_kennzeichen_und_antwort(self):
        self.api.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            gf.poste(KANAL, self.a)
        self.assertEqual(next(iter(self.marker().values()))["status_s1"], "upload_laeuft")
        self.api.side_effect = None
        gf.produziere(KANAL)
        self.bau.assert_not_called()
        self.api.assert_called_once()

    def test_timeout_nach_sendung_kein_zweiter_versand(self):
        self.api.side_effect = TimeoutError("interner Inhalt")
        with self.assertRaises(SystemExit):
            gf.produziere(KANAL)
        protokoll = gf._tag(TAG)[-1]["fehler"]
        self.assertIn("unklar", protokoll)
        self.assertNotIn("interner Inhalt", protokoll)
        self.api.side_effect = None
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"
        gf.produziere(KANAL)
        self.assertIn("Duplikat", gf.poste(KANAL, self.b))
        self.assertEqual((self.bau.call_count, self.upload.call_count, self.api.call_count), (1, 1, 1))

    def test_api_unbelegt_oder_widerspruechlich(self):
        for antwort in [(200, {}), (201, []), (202, None), (200, {"id": " "}), (201, {"_id": True}),
                        (202, {"success": False, "id": "eins"}), (201, {"id": "eins", "error": "Nein"}),
                        (200, {"id": "eins", "status": "failed"}), (201, {"id": "eins", "post": {}}),
                        (200, {"id": "eins", "post": {"id": "zwei"}}), (202, {"status": "queued"}),
                        (500, {"error": "unbekannt"}), (503, {})]:
            with self.subTest(antwort=antwort):
                post.POSTED.write_text("{}")
                self.api.reset_mock()
                self.api.return_value = antwort
                with self.assertRaisesRegex(RuntimeError, "unklar"):
                    gf.poste(KANAL, self.a)
                self.assertNotEqual(next(iter(self.marker().values()))["status_s1"], "gepostet")
                self.assertIn("Duplikat", gf.poste(KANAL, self.b))
                self.api.assert_called_once()

    def test_echte_annahme_mit_laufender_veroeffentlichung(self):
        # Alle 35 Einträge in gf/posted.json tragen status "publishing".
        self.api.return_value = (201, {"post": {"_id": "abc", "status": "publishing"}, "message": "ok"})
        self.assertTrue(gf.poste(KANAL, self.a).startswith("gepostet"))
        eintrag = next(iter(self.marker().values()))
        self.assertEqual((eintrag["status_s1"], eintrag["antwort"]), ("gepostet", {"_id": "abc", "status": "publishing"}))

    def test_vor_post_darf_wiederangelaufen_werden(self):
        self.sync.side_effect = RuntimeError("nicht gesichert")
        with self.assertRaisesRegex(RuntimeError, "nicht gesichert"):
            gf.poste(KANAL, self.a)
        self.upload.assert_not_called()
        self.sync.side_effect = None
        self.upload.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            gf.poste(KANAL, self.a)
        self.upload.side_effect = None
        self.upload.return_value = ""
        with self.assertRaises(RuntimeError):
            gf.poste(KANAL, self.a)
        self.api.assert_not_called()
        self.assertFalse(self.marker())
        self.upload.return_value = "lokal"
        self.assertTrue(gf.poste(KANAL, self.a).startswith("gepostet"))
        self.api.assert_called_once()

    def test_paralleler_marker_nach_abgleich_stoppt_vor_upload(self):
        def fremder_marker(*args):
            fremd = dict(konto="test", zeit=TAG, termin_id=self.tid, status_s1="upload_laeuft")
            post.POSTED.write_text(json.dumps(self.marker() | {"out/ai-tricks/fremd": fremd}))

        self.sync.side_effect = fremder_marker
        with self.assertRaisesRegex(RuntimeError, "Termin"):
            gf.poste(KANAL, self.a)
        self.assertIn("out/ai-tricks/fremd", self.marker())
        self.upload.assert_not_called()
        self.api.assert_not_called()

    def test_qc_ordner_statt_neuester_datei(self):
        os.utime(self.b/"script.json", (2_000_000_000, 2_000_000_000))
        gf.produziere(KANAL)
        self.assertEqual(self.ton.call_args.args[0], self.a)
        self.assertEqual(gf._tag(TAG)[-1]["ordner"], self.a.name)

    def test_altvertrag_nur_eindeutiger_titel(self):
        os.utime(self.b/"script.json", (2_000_000_000, 2_000_000_000))
        self.bau.return_value = "Mathe", {"ok": True}, False
        gf.produziere(KANAL)
        self.assertEqual(self.ton.call_args.args[0], self.a)

    def test_altvertrag_gleicher_titel_in_zwei_ordnern_sperrt(self):
        (self.b/"script.json").write_text((self.a/"script.json").read_text())
        self.bau.return_value = "Mathe", {"ok": True}, False
        with self.assertRaises(SystemExit):
            gf.produziere(KANAL)
        self.assertIn("mehrdeutig", gf._tag(TAG)[-1]["fehler"])
        self.upload.assert_not_called()

    def test_fremdes_ziel_oder_abweichender_titel_nie_verwenden(self):
        for ziel in (self.b, self.root, self.a / "fehlt"):
            with self.subTest(ziel=ziel):
                self.bau.return_value = "Mathe", {"ok": True, "ordner": str(ziel)}, False
                with self.assertRaises(SystemExit):
                    gf.produziere(KANAL)
                self.assertFalse(auto.STATE.exists())
                self.upload.assert_not_called()
