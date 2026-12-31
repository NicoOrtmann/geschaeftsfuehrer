"""31.12.: Die Automatik darf sich nicht selbst aussperren. Nur synthetische Daten, keine Dienste."""
import datetime
import json
import os
import pathlib
import runpy
import shutil
import subprocess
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
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg fehlt")
        self.o = tmp(self)   # eigenes Video: test_betrieb ueberschreibt das gemeinsame im selben Lauf
        ton = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=450"]
        subprocess.run([*ton, "-t", "5", str(self.o / "voice.mp3")], check=True)
        subprocess.run([*ton, "-f", "lavfi", "-i", "color=black:size=180x320:rate=10", "-t", "5",
                        str(self.o / "video.mp4")], check=True)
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


class Ausfallquote(unittest.TestCase):
    TAG = "2026-12-16"

    def quote(self, ergebnis, echoes_aktiv=False):
        """ergebnis(i, kanal) -> Post-Text oder None (Fehler) je Termin des Tages."""
        d = tmp(self)
        (d / "konten.json").write_text(json.dumps({"neu": dict(aktiv=echoes_aktiv, nischen=["geschichte"]),
                                                   "tryai": dict(aktiv=True, nischen=["ai-tricks"])}))
        zeilen = []
        for i, (uhr, kanal) in enumerate(gf.termine.PLAN):
            post_ = ergebnis(i, kanal)
            zeilen.append(dict(nische=kanal, ereignis="video" if post_ else "fehler", post=post_,
                               **gf.termine.dispatch(kanal, f"{self.TAG}T{uhr}:00+01:00", f"lauf{i}", 1)))
        with patch.object(gf, "ROOT", d), patch.object(gf, "_tag", side_effect=lambda t: zeilen if t == self.TAG else []), \
                patch.object(gf, "kalibrierung_stand", return_value="Probe"), patch.object(gf, "log") as log:
            alarme = gf.ueberwachung(self.TAG, pushen=False)[1]
        return log.call_args.kwargs["termine"]["ausfallquote"], [a[0] for a in alarme]

    PAUSE = "ausgelassen (Kanal pausiert, nicht gebaut)"
    LIMIT = "ausgelassen (Tageslimit erreicht, nicht gebaut)"

    def test_pause_und_limit_sind_kein_ausfall(self):
        tag = lambda i, k: self.PAUSE if k == "geschichte" else "gepostet" if i < 4 else self.LIMIT
        self.assertEqual(self.quote(tag), (0, []))
        # Auch ein Anbieterfehler im Slot des pausierten Kanals zählt nicht.
        self.assertEqual(self.quote(lambda i, k: None if k == "geschichte" else "gepostet"), (0, []))

    def test_echte_ausfaelle_alarmieren_weiter(self):
        for defekt in (None, "gesperrt (QC)"):
            with self.subTest(defekt=defekt):
                quote, alarme = self.quote(lambda i, k: self.PAUSE if k == "geschichte" else defekt)
                self.assertEqual((quote, len(alarme)), (1, 1))
        quote, alarme = self.quote(lambda i, k: None, echoes_aktiv=True)
        self.assertEqual((quote, len(alarme)), (1, 1))


class AnbieterAusfall(unittest.TestCase):
    """gf.py als Programm: freellm_bereit() scheitert vor dem eigentlichen Lauf."""

    def lauf(self, befehl, posten="1"):
        if not getattr(sys, "offline_guard", False):
            self.skipTest("schreibt Zustand, nur in der Prüfkopie")
        d = tmp(self)
        (d / "posted.json").write_text("{}")
        self.addCleanup((GF / "ausfall_alarm.json").unlink, missing_ok=True)
        with patch.object(post, "POSTED", d / "posted.json"), patch.object(sys, "argv", ["gf.py", *befehl]), \
                patch.dict(os.environ, {"GF_POSTEN": posten, "NTFY_TOPIC": "probe"}), \
                patch.object(auto, "freellm_bereit", side_effect=RuntimeError("Anbieter aus")), \
                patch("urllib.request.urlopen") as netz, self.assertRaises(SystemExit):
            runpy.run_path(str(GF / "gf.py"), run_name="__main__")
        return netz.call_count

    def test_produziere_prueft_den_ausfall_trotzdem(self):
        self.assertEqual(self.lauf(["produziere", "ai-tricks"]), 1)

    def test_ohne_posten_oder_beim_planen_kein_alarm(self):
        self.assertEqual(self.lauf(["produziere", "ai-tricks"], posten="0"), 0)
        self.assertEqual(self.lauf(["plan"]), 0)


class OhneRemotion(unittest.TestCase):
    """Alter Render-Weg: ohne Urteil gibt es keine Code-Messung, also auch kein Video."""

    def bauen(self, urteil):
        if not getattr(sys, "offline_guard", False):
            self.skipTest("nur in der Prüfkopie")
        import team, medien, test_q28_durchgang as durchgang
        h = durchgang.Durchgang("test_echoes_zulaessig")
        self.addCleanup(h.doCleanups)
        h.setUp()
        h.enterContext(patch.dict(auto.NICHEN["geschichte"], render="ffmpeg", noten_sperre_aktiv=False))
        os.environ["GF_GEPLANT"] = durchgang.TAG + "T09:07:00+01:00"

        def render(ordner, *a):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=s=108x192:d=2",
                            str(ordner / "video.mp4")], check=True)

        def regie(d, nische, cfg, ordner):
            n = len(d["zeilen"])
            return [[ordner / "bild.jpg"]] * n, team.MIN_ECHTE_BILDER, [{}] * n

        with patch.object(medien, "render_v3", side_effect=render), patch.object(team, "bildregie", side_effect=regie), \
                patch.object(kritiker_video, "pruefen", return_value=urteil):
            return team.bauen("geschichte", [])

    def test_ohne_urteil_harter_abbruch(self):
        with self.assertRaisesRegex(RuntimeError, "Video-Kritiker nicht erreichbar"):
            self.bauen(None)

    def test_niedrige_note_baut_weiter(self):
        self.assertFalse(self.bauen({"note": 4})[2])


class LimitNachAbgleich(unittest.TestCase):
    def poste(self, fremde):
        if not getattr(sys, "offline_guard", False):
            self.skipTest("nur in der Prüfkopie")
        import test_q28_termine as termine_test
        h = termine_test.Termin("test_anderer_ordner_andere_aufgabe_gleicher_termin")
        self.addCleanup(h.doCleanups)
        h.setUp()

        def abgleich(*a):   # parallele Läufe kommen erst mit dem Git-Abgleich an
            p = h.marker()
            p.update({f"fremd{i}": dict(konto="test", zeit=termine_test.TAG + f"T0{i}:00", termin_id=f"x{i}")
                      for i in range(fremde)})
            post.POSTED.write_text(json.dumps(p))

        h.sync.side_effect = abgleich
        return gf.poste(termine_test.KANAL, h.a), h

    def test_limit_nach_abgleich_erreicht(self):
        ergebnis, h = self.poste(4)
        self.assertEqual(ergebnis, "Tageslimit erreicht")
        h.upload.assert_not_called()
        h.api.assert_not_called()
        self.assertEqual(sorted(h.marker()), [f"fremd{i}" for i in range(4)])

    def test_unter_dem_limit_wird_gepostet(self):
        ergebnis, h = self.poste(3)
        self.assertTrue(ergebnis.startswith("gepostet"), ergebnis)
        h.api.assert_called_once()


class Zeichenbudget(unittest.TestCase):
    """31.12.: heute 984 verbraucht, Budget 1441, Text 514. Zu wenig fuer den Termin, obwohl 38605 frei waren."""
    def sprich(self, verbraucht, frei, laenge):
        import elevenlabs as el
        ordner = tmp(self)
        reset = {"next_character_count_reset_unix": __import__("time").time() + 26.4 * 86400}
        with patch.object(el, "VERBRAUCH", ordner / "el.json"), patch.object(el, "CACHE", ordner / "cache"), \
                patch.object(el, "kontingent", return_value=(frei, reset)), \
                patch.object(el, "_req", side_effect=ConnectionError("bis zum Dienst gekommen")) as dienst:
            el.VERBRAUCH.write_text(json.dumps({datetime.date.today().isoformat(): verbraucht}))
            try:
                el.tts(["x" * laenge], {"voice_id": "Probe"}, ordner)
            except (RuntimeError, ConnectionError) as e:
                return str(e), dienst.called

    def test_ein_tag_darf_mehr_verbrauchen(self):
        self.assertEqual(self.sprich(984, 38605, 514), ("bis zum Dienst gekommen", True))

    def test_grenze_und_reserve_bleiben(self):
        for verbraucht, frei, grund in ((2700, 38605, "Tageslimit"), (0, 1900, "Reserve bleibt")):
            with self.subTest(grund):
                text, dienst = self.sprich(verbraucht, frei, 514)
                self.assertIn(grund, text)
                self.assertFalse(dienst)


if __name__ == "__main__":
    unittest.main()
