"""31.12.: Die Automatik darf sich nicht selbst aussperren. Nur synthetische Daten, keine Dienste."""
import datetime
import json
import os
import pathlib
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
GF = ROOT / "gf"
sys.path.insert(0, str(GF))
sys.modules.setdefault("lernen", types.SimpleNamespace(main=lambda: None))

import auto  # noqa: E402
import gf  # noqa: E402
import kritiker_check  # noqa: E402
import kritiker_video  # noqa: E402
import post  # noqa: E402
import serie  # noqa: E402
import stimmen  # noqa: E402
import tonabnahme  # noqa: E402

AUS = {"elevenlabs": {"voice_id": "Probe"}, "nur_elevenlabs": True, "noten_sperre_aktiv": False}
AN = dict(AUS, noten_sperre_aktiv=True)


def vor(stunden):
    return (datetime.datetime.now() - datetime.timedelta(hours=stunden)).isoformat(timespec="minutes")


def tmp(fall):
    return pathlib.Path(fall.enterContext(tempfile.TemporaryDirectory()))


class SkriptNote(unittest.TestCase):
    def test_niedrig_oder_fehlend_sperrt_nicht_ohne_schalter(self):
        for note in (4, 7.99, None, float("nan")):
            with self.subTest(note=note):
                self.assertIsNone(stimmen.sperre_vor_dienst(AUS, note))
                stimmen.freigabe(AUS, note)

    def test_mit_schalter_sperrt_sie_weiter(self):
        for note, grund in ((7.99, "skript_note_unter_8"), (None, "skript_note_fehlt")):
            with self.subTest(note=note), self.assertRaisesRegex(RuntimeError, grund):
                stimmen.freigabe(AN, note)
        stimmen.freigabe(AN, 8)

    def test_stimmprofil_bleibt_hart(self):
        with self.assertRaisesRegex(RuntimeError, "stimmprofil_fehlt"):
            stimmen.freigabe(dict(AUS, elevenlabs={}), 10)

    def test_keine_ersatzstimme_bei_dienstfehler(self):
        with patch("elevenlabs.tts", side_effect=RuntimeError("Timeout")) as tts, \
                patch.object(stimmen, "sprechfassung") as ersatz, \
                self.assertRaisesRegex(RuntimeError, "keine Ersatzstimme"):
            stimmen.stimme(["Probe"], AUS, tmp(self), "Probe", skript_note=4)
        tts.assert_called_once()
        ersatz.assert_not_called()


class Tonabnahme(unittest.TestCase):
    def setUp(self):
        quelle = GF / "out/fixture/spanisch-lernplan-synthetisch"
        if not quelle.exists():
            self.skipTest("nur im Offline-Runner mit Testvideo")
        self.o = tmp(self)
        for name in ("video.mp4", "voice.mp3"):
            shutil.copy(quelle / name, self.o / name)
        profil = tonabnahme.profil("elevenlabs", AUS)
        self.s = dict(stimme="elevenlabs", soll_motor="elevenlabs", stimmprofil=profil, soll_profil=profil,
                      zeilen=["Probe"], quelle="https://example.org", hook_beleg=["Beleg"])

    def pruefe(self, cfg, nische="ai-tricks", **delta):
        (self.o / "script.json").write_text(json.dumps(self.s | delta))
        return tonabnahme.automatisch(self.o, nische, cfg)

    def test_note_sperrt_nur_mit_schalter(self):
        for noten in (dict(video_note=4, skript_note=5), dict(video_note=None, skript_note=None), {}):
            with self.subTest(noten=noten):
                self.assertIsNotNone(self.pruefe(AUS, **noten))
                self.assertIsNone(self.pruefe(AN, **noten))
        self.assertIsNone(self.pruefe(AN, video_note=9, skript_note=7))
        self.assertIsNone(self.pruefe(AN, video_note=7, skript_note=9))
        self.assertIsNotNone(self.pruefe(AN, video_note=8, skript_note=8))

    def test_harte_tore_bleiben_ohne_schalter(self):
        self.assertIsNone(self.pruefe(AUS, ausweichstimme="ersatz"))
        self.assertIsNone(self.pruefe(AUS, stimmprofil="fremd"))
        self.assertIsNone(self.pruefe(AUS, nische="geschichte", hook_beleg=[]))
        (self.o / "SPERREN").write_text("harte Sperre")
        self.assertIsNone(self.pruefe(AUS))


class VideoKritikerWeg(unittest.TestCase):
    def setUp(self):
        self.o = tmp(self)
        (self.o / "video.mp4").write_bytes(b"v1")
        self.messung = {"erster": 1.0, "dauer": 30}
        self.enterContext(patch.object(kritiker_check, "messen", side_effect=lambda v: dict(self.messung)))

    def test_ohne_schalter_entscheidet_die_messung(self):
        urteil, protokoll = kritiker_video.umbau_schleife(self.o, lambda: None, self.fail, 8, note_pflicht=False)
        self.assertIsNone(urteil["note"])
        self.assertEqual(urteil["harte_sperren"], [])
        self.assertEqual(len(protokoll), 1)

    def test_mit_schalter_bleibt_es_ein_slot_fehler(self):
        with self.assertRaisesRegex(RuntimeError, "Slot-Fehler"):
            kritiker_video.umbau_schleife(self.o, lambda: None, self.fail, 8, note_pflicht=True)

    def test_harte_code_sperre_wird_auch_ohne_kritiker_umgebaut_oder_bleibt(self):
        sperren = lambda u: [{"code": "erster", "text": "spät"}] if u["messung"]["erster"] > 2 else []
        for neu, rest in ((1.0, []), (5.0, ["erster"])):
            with self.subTest(neu=neu):
                self.messung["erster"] = 5.0
                urteil, _ = kritiker_video.umbau_schleife(
                    self.o, lambda: None, lambda p: self.messung.update(erster=neu), 8, sperren=sperren, note_pflicht=False)
                self.assertEqual([v["code"] for v in urteil["harte_sperren"]], rest)


def eintrag(zeit, **kw):
    e = dict(hook="Hör auf, so zu fragen!", thema="alt", quelle="https://example.org/a", mechanismus="warnung",
             domaene="lernen", familie=None, titel="Alt", zeit=zeit)
    return e | kw


class Rotation(unittest.TestCase):
    KANDIDAT = dict(hook="Nie wieder Textwüsten", thema="neu", quelle="https://example.org/b", domaene="lernen")

    def test_alte_posts_sperren_mechanismus_und_domaene_nicht(self):
        alt = [eintrag(vor(24 * 14))]
        self.assertEqual(serie.sperren("ai-tricks", self.KANDIDAT, alt), [])
        self.assertNotIn("warnung", serie.mechanismus_plan("ai-tricks", alt)[1])
        self.assertEqual(serie.gesperrte(alt, "domaene", serie.SPERRE_DOMAENE), set())

    def test_frische_posts_sperren_weiter(self):
        neu = [eintrag(vor(71))]
        gruende = serie.sperren("ai-tricks", self.KANDIDAT, neu)
        self.assertEqual(len(gruende), 2, gruende)
        self.assertIn("warnung", serie.mechanismus_plan("ai-tricks", neu)[1])
        self.assertEqual(serie.gesperrte(neu, "domaene", serie.SPERRE_DOMAENE), {"lernen"})

    def test_grenze_72_stunden(self):
        self.assertFalse(serie.frisch(eintrag(vor(73))))
        self.assertTrue(serie.frisch(eintrag(vor(71))))

    def test_ohne_oder_mit_unlesbarem_zeitstempel_gilt_als_frisch(self):
        # Unbekanntes Alter lockert nichts. Jeder Schreiber setzt "zeit"; ein solcher Eintrag sortiert zuerst
        # und fällt nach drei datierten Posts aus dem Fenster.
        for zeit in ("", "kaputt"):
            self.assertTrue(serie.frisch(eintrag(zeit)))
        self.assertTrue(serie.frisch({}))

    def test_echoes_zahlquote_nur_aus_frischen_posts(self):
        alt = [eintrag(vor(200), mechanismus="zahl")] * 8
        self.assertNotIn("zahl", serie.mechanismus_plan("geschichte", alt)[1])
        self.assertIn("zahl", serie.mechanismus_plan("geschichte", [eintrag(vor(1), mechanismus="zahl")] * 8)[1])

    def test_quelle_hook_thema_bleiben_auch_alt_hart(self):
        alt = [eintrag(vor(24 * 14))]
        for delta in (dict(quelle="https://example.org/a"), dict(hook="Hör auf, so zu fragen!"), dict(thema="alt")):
            with self.subTest(delta=delta):
                self.assertTrue(serie.sperren("ai-tricks", self.KANDIDAT | delta, alt))


class Pause(unittest.TestCase):
    def test_pausierter_kanal_wird_nicht_gebaut(self):
        import team
        d = tmp(self)
        konten = {"neu": dict(aktiv=False, nischen=["geschichte"]), "tryai": dict(aktiv=True, nischen=["ai-tricks"])}
        (d / "konten.json").write_text(json.dumps(konten))
        with patch.object(gf, "ROOT", d):
            self.assertTrue(gf.pausiert("geschichte"))
            self.assertFalse(gf.pausiert("ai-tricks"))
            with patch.object(gf, "log") as log, patch.object(team, "bauen") as bauen:
                gf._produziere("geschichte", {})
        bauen.assert_not_called()
        self.assertIn("pausiert", log.call_args.kwargs["post"])


class AusfallAlarm(unittest.TestCase):
    def setUp(self):
        self.d = tmp(self)
        self.enterContext(patch.object(gf, "ROOT", self.d))
        self.enterContext(patch.object(post, "POSTED", self.d / "posted.json"))
        self.enterContext(patch.object(gf, "log"))
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "1"}))
        self.push = self.enterContext(patch.object(gf, "_push", return_value=True))

    def posts(self, *eintraege):
        (self.d / "posted.json").write_text(json.dumps(
            {str(i): dict(konto="tryai", zeit=vor(h), status_s1=s) for i, (h, s) in enumerate(eintraege)}))

    def test_einmal_je_ausfall(self):
        self.posts((30, "gepostet"), (1, "ausgang_unbekannt"))
        for _ in range(3):
            gf.ausfall_pruefen()
        self.push.assert_called_once()
        self.posts((26, "gepostet"))   # neuer Post, danach erneut Stille
        gf.ausfall_pruefen()
        self.assertEqual(self.push.call_count, 2)

    def test_kein_alarm_bei_frischem_post_oder_posten_aus(self):
        self.posts((23, "gepostet"))
        gf.ausfall_pruefen()
        self.posts((48, "gepostet"))
        with patch.dict(os.environ, {"GF_POSTEN": "0"}):
            gf.ausfall_pruefen()
        self.push.assert_not_called()

    def test_fehlgeschlagene_meldung_wird_wiederholt(self):
        self.posts((48, "gepostet"))
        self.push.return_value = False
        gf.ausfall_pruefen()
        gf.ausfall_pruefen()
        self.assertEqual(self.push.call_count, 2)


if __name__ == "__main__":
    unittest.main()
