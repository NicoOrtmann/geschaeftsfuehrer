"""Nur Attrappen im gesperrten Offline-Runner."""
from contextlib import redirect_stdout
from datetime import date
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

if not getattr(sys, "offline_guard", False):
    raise RuntimeError("Über tools/gf_offline.py q28_diagnose starten")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import diagnose_2812 as diagnose
import termine

TAG = date(2026, 12, 28)


def event(i=0, nr=1, post=None, lauf="a", tag=TAG, offset="+01:00", **kw):
    uhr, kanal = termine.PLAN[i]
    return dict(ereignis="video" if post else "fehler", post=post, nische=kanal,
                **termine.dispatch(kanal, f"{tag}T{uhr}:00{offset}", lauf, nr), **kw)


class Diagnose(unittest.TestCase):
    def setUp(self):
        self.assertEqual(Path(diagnose.__file__).parent, ROOT / "gf")
        self.pfad = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.log = self.pfad / f"{TAG}.jsonl"

    def messen(self, *zeilen, tag=TAG):
        log = self.pfad / f"{tag}.jsonl"
        roh = b"\n".join(z if isinstance(z, bytes) else json.dumps(z).encode() for z in zeilen)
        log.write_bytes(roh)
        werte, reserve, info, gruende, events = diagnose.auswerten(self.pfad, tag)
        self.assertEqual(log.read_bytes(), roh)
        self.assertEqual(len(werte), 14)
        return werte[str(tag), "geschichte"], reserve, info[str(tag)], gruende, events[str(tag)]

    def test_ausgelassen_ist_kein_bau(self):
        fehler = event(fehler="Skript-Note 4.5 < 8")
        sperre = event(nr=2, post="ausgelassen (Hook-Zeile ohne Beleg)", sperrt=True)
        neu = event(lauf="b", fehler="Skript-Note 3.5 < 8")
        reserve = event(6, post="ausgelassen (Reserve ohne Freigabe)", lauf="c")
        d, r, info, g, e = self.messen(fehler, fehler, sperre, neu, reserve)
        self.assertEqual((d["IDs"], d["Erst"], d["Wdh"], d["Wdh-IDs"]), (2, 2, 2, 1))
        self.assertEqual((d["Bau"], d["Sperre"], d["Offen"], r["Sperre"]), (0, 2, 2, 1))
        self.assertEqual((info["identische Dubletten"], info["Neustarts"]), (1, 1))
        self.assertEqual((e["Skriptnote unter 8"], g["Skriptnote unter 8"]), (2, 1))

    def test_wiederholung_bau_ist_weder_freigabe_noch_post(self):
        for post, frei, status in (("gesperrt", 0, "Sperre"), ("Posten aus", 1, "Test"),
                                   ("gepostet", 1, "Gemeldet")):
            with self.subTest(post=post):
                d, *_ = self.messen(event(nr=2, post=post, ordner="probe"), event())
                self.assertEqual((d["Bau nach Wdh"], d["Frei nach Wdh"], d[status], d["Belegt"]),
                                 (1, frei, 1, 0))

    def test_oeffentlich_nur_mit_positiver_bestaetigung_und_beleg(self):
        for flag, beleg, erwartet in [(True, "", 0), (True, " ", 0), (1, "id", 0), (False, "id", 0),
                                       (True, True, 0), (True, "id", 1)]:
            d, *_ = self.messen(event(post="gepostet", plattform_beleg=beleg, oeffentlich_bestaetigt=flag))
            self.assertEqual(d["Belegt"], erwartet)
        d, *_ = self.messen(event(post="gepostet", sperrt=True, oeffentlich_bestaetigt=True, plattform_beleg="id"))
        self.assertEqual(d["Offen"], 4)

    def test_luecken_und_altformat_ohne_rueckschluss_aus_uhrzeit(self):
        alt = dict(ereignis="video", zeit="08:07", nische="geschichte", post="gepostet")
        d, _, info, *_ = self.messen(alt, b"{", b"\xff", b"[]", dict(ereignis="alt"), event(nr=2))
        self.assertEqual((info["defekt"], info["ohne Zuordnung"], info["Format unbekannt"]), (3, 1, 1))
        self.assertEqual((d["Erst"], d["Wdh"], d["Offen"], info["Versuchslücke"]), (0, 1, 4, 1))
        werte, _, hinweise, *_ = diagnose.auswerten(self.pfad, TAG)
        self.assertEqual(werte["2026-12-22", "ai-tricks"]["Offen"], 4)
        self.assertEqual(hinweise["2026-12-22"]["Datei fehlt oder umgeleitet"], 1)

    def test_konflikt_und_ungueltige_id(self):
        for z in (event(post="gepostet"), event(2), dict(event(), versuch=True),
                  dict(event(), termin_id=[]), dict(event(), geplant=None)):
            d, _, info, *_ = self.messen(event(), z)
            self.assertGreater(info["Konflikt"], 0)
            self.assertEqual((d["Offen"], d["Gemeldet"]), (4, 0))

    def test_posten_ohne_rueckmeldung(self):
        d, *_ = self.messen(event(fehler="Posten: Timeout", ordner="probe"))
        self.assertEqual((d["Bau"], d["Gemeldet"], d["Offen"]), (1, 0, 4))

    def test_planzeit_berlin_sommer_winter(self):
        for tag, offset, utc in [(TAG, "+01:00", "08:07"), (date(2026, 6, 1), "+02:00", "07:07")]:
            z = event(tag=tag, offset=offset)
            self.assertIn(utc, z["termin_id"])
            d, *_ = self.messen(z, tag=tag)
            self.assertEqual(d["IDs"], 1)
            d, *_ = self.messen(dict(z, termin_id="falsch"), tag=tag)
            self.assertEqual(d["IDs"], 0)

    def test_bericht_ohne_freitext(self):
        self.messen(event(fehler="VERTRAULICH", lauf="VERTRAULICH"),
                    event(2, post="gepostet (VERTRAULICH)", lauf="b"))
        with redirect_stdout(io.StringIO()) as ausgabe:
            diagnose.bericht(self.pfad, TAG)
        self.assertNotIn("VERTRAULICH", ausgabe.getvalue())
        self.assertIn("| Summe | 56 | 2 |", ausgabe.getvalue())
