"""Reine Plan- und Props-Prüfung. Kein Remotion-Prozess, keine Mediendateien."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

if not getattr(sys, "offline_guard", False):
    raise RuntimeError("Nur über tools/gf_offline.py q28_bildtext")
sys.path.insert(0, str(Path.cwd() / "gf"))
import auto, kritiker_check, looks, tryai_studio as studio

ZEILEN = ["Was fehlt in deiner ersten Terminübersicht?", "Du hast 12 Minuten.",
          "Der Kalender zeigt einen Block.", "Ergänze die Pausen.", "Jetzt sind beide Zeiten da.",
          "Kommentiere PLAN"]
A = "Der Kalender enthält einen einzigen Eintrag und nennt keine Pause."
B = "09:00 bis 09:12 Aufgabe. Danach Pause."
K = {"prompt_schlecht": "Plane den Tag.", "prompt_gut": "Plane den Tag.\n\nErgänze die Pausen.",
     "hook": ["ALTER", "TITEL"]}


def plan(szenen, prompt=K["prompt_gut"], zeilen=ZEILEN):
    return studio.pruefen({"szenen": szenen}, "editorial_karussell",
                          dict(K, prompt_gut=prompt), A, B, {"zeilen": zeilen})


class Bildtext(unittest.TestCase):
    def test_titel_aus_endfassung_ohne_abgeschnittenes_wort(self):
        for start in ({"art": "titel", "zeile1": "Veralteter Titel", "zeile2": "100%"},
                      {"art": "terminal"}, {}, None):
            with self.subTest(start=start):
                szene = plan([start])["szenen"][0]
                self.assertEqual(szene["art"], "titel")
                self.assertEqual(kritiker_check.hook_text({"szenen": [dict(szene, s=0)]}), ZEILEN[0])

    def test_leere_regie_und_vergleich_nur_im_cta(self):
        for roh in ([], [None] * 6, [{"art": "chat", "seite": "vorher"}] * 5 + [{"art": "vorher_nachher"}]):
            with self.subTest(roh=roh), patch.object(studio.random, "choice", side_effect=lambda seq: seq[0]):
                szenen = plan(roh)["szenen"]
                self.assertEqual(len(szenen), len(ZEILEN))
                karten = [z for z in szenen[1:-1] if z["art"] == "vorher_nachher"]
                self.assertEqual([(z["vorher"], z["nachher"]) for z in karten], [(A, B)])

    def test_echter_chat_bleibt_erhalten_ohne_falsche_badges(self):
        roh = [{}, {"art": "chat", "seite": "vorher", "antwort": "falsch"},
               {"art": "chat", "seite": "nachher", "antwort": A, "marke": "ZU LANG", "durchstreichen": True},
               {"art": "terminal"}, {"art": "titel"}, {"art": "titel"}]
        szenen = plan(roh)["szenen"]
        self.assertEqual([(z["prompt"], z["antwort"]) for z in szenen if z["art"] == "chat"],
                         [(K["prompt_schlecht"], A), (K["prompt_gut"], B)])
        self.assertNotIn("vorher_nachher", [z["art"] for z in szenen])
        self.assertFalse(szenen[2].get("durchstreichen"))
        self.assertNotEqual(szenen[2].get("marke"), "ZU LANG")

    def test_terminal_zeigt_auch_den_getesteten_zusatz(self):
        for prompt in (K["prompt_gut"], "Plane den Tag. " * 11 + "Nenne Anfang, Ende und Pausen.",
                       "Kundennummernzeile " * 11 + "Zeige alle."):
            with self.subTest(zeichen=len(prompt)):
                self.assertLessEqual(len(prompt), 220)
                szene = plan([{}, {"art": "terminal"}, {"art": "vorher_nachher"}], prompt)["szenen"][1]
                if szene["art"] == "terminal":
                    self.assertLessEqual(len(szene["zeilen"]), 6)
                    self.assertTrue(all(len(z) <= 38 for z in szene["zeilen"]))
                    sichtbar = " ".join(szene["zeilen"])
                else:
                    self.assertEqual((szene["art"], szene["seite"]), ("chat", "nachher"))
                    sichtbar = szene["prompt"]
                self.assertEqual(sichtbar.split(), prompt.split())

    def test_zahl_ist_ganz_und_einheit_stimmt(self):
        for satz, wert, einheit in [("Du hast 12 Minuten.", 2, "Minuten"), ("Preis 1,5 Euro", "1,5", "Euro"),
                                    ("Preis 1,5 Euro", 5, "Euro"), ("Heute -12 Grad", 12, "Grad"),
                                    ("Zeit sparen", len(B), "Prozent"), ("Preis 12 Euro", 12, "Tage")]:
            with self.subTest(satz=satz, wert=wert):
                z = plan([{}, dict(art="zahl", wert=wert, einheit=einheit, max=9000)],
                         zeilen=[ZEILEN[0], satz, *ZEILEN[2:]])["szenen"][1]
                self.assertEqual((z["art"], z.get("a_wert"), z.get("b_wert")), ("balken", len(B), len(A)))
                self.assertNotIn("max", z)
        gut = plan([{}, dict(art="zahl", wert=12, einheit="Minuten")])["szenen"][1]
        self.assertEqual((gut["art"], gut["wert"], gut["einheit"]), ("zahl", 12, "Minuten"))

    def test_keine_teilwoerter(self):
        for woerter, soll in [(["Kai", "Tag"], "titel"), (["Kalender", "Block"], "wort")]:
            with self.subTest(woerter=woerter):
                z = plan([{}, {"art": "vorher_nachher"}, dict(art="wort", worte=woerter)],
                         zeilen=[*ZEILEN[:2], "Kalender mit Block für die Kaimauer am Montag.", *ZEILEN[3:]])["szenen"][2]
                self.assertEqual(z["art"], soll)

    def test_untaugliche_regie_verliert_den_prompt_nicht(self):
        for szene in [dict(art="chat", seite="Normal"), dict(art="wort", worte=12),
                      dict(art="liste", punkte=False, schritt=float("inf"))]:
            with self.subTest(szene=szene):
                szenen = plan([{}, szene, {}, {}, {"art": "terminal"}, {}])["szenen"]
                if szene["art"] == "chat":
                    self.assertEqual(szenen[1]["antwort"], A)
                self.assertIn("vorher_nachher", [s["art"] for s in szenen[1:-1]])
                self.assertEqual(szenen[-2]["art"], "terminal")

    def test_beschriftung_ohne_getrennte_woerter(self):
        szenen = plan([{}, dict(art="liste", punkte=["Schritt eins", "Lange Aufgabe mit Terminübersicht"]),
                      dict(art="vorher_nachher")])["szenen"]
        self.assertEqual((szenen[1]["art"], szenen[1]["zeile1"]), ("titel", ZEILEN[1]))

    def test_tracker_verwirft_defekte_oder_abgeschnittene_beschriftung(self):
        for labels in (True, "Eins", ["Anfang", "Lernplanüberprüfung", "Ende"], ["A", "B", "C"]):
            with self.subTest(labels=labels):
                r = dict(tracker={"labels": labels}, szenen=[{}, dict(art="vorher_nachher", tag="Vollständige Aufgabenbeschreibung")])
                p = studio.pruefen(r, "tages_sprint", K, A, B, {"zeilen": ZEILEN})
                self.assertEqual(p["tracker"]["labels"], labels if labels == ["A", "B", "C"] else [])
                self.assertEqual(p["szenen"][1]["tag"], "")

    def test_render_props_ersetzen_vertauschte_label_und_antworten(self):
        temp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(studio, "STUDIO", temp))
        self.enterContext(patch.object(studio.shutil, "copy"))
        prozess = self.enterContext(patch.object(studio.subprocess, "run"))
        prozess.return_value.returncode = 0
        self.enterContext(patch.object(looks, "lautheit_normalisieren", return_value=(None, None, None)))
        self.enterContext(patch.object(looks, "ton_pfad", return_value=None))
        for sprache, wahl in [("de", {"look": "bloecke", "komposition": "TryBloecke", "cover": "split"}),
                              ("en", None)]:
            p = plan([{}, dict(art="vorher_nachher", vorher=B, nachher=A, label_v="NACHHER", label_n="VORHER")])
            studio.render(temp, p, {"zeilen": ZEILEN}, [], [0, 1.6, 4, 6, 8, 10, 12], 12, sprache=sprache, wahl=wahl)
            props = json.loads((temp / "props.json").read_text(encoding="utf-8"))
            karte = props["szenen"][1]
            self.assertEqual((karte["vorher"], karte["nachher"]), (A, B))
            self.assertEqual((karte["label_v"], karte["label_n"]),
                             (looks.texte(sprache)["vorher"], looks.texte(sprache)["nachher"]))
            self.assertEqual(kritiker_check.hook_text(props), ZEILEN[0])
            self.assertEqual(props["szenen"][-1]["worte"][-1], "PLAN")
        self.assertEqual(prozess.call_count, 2)
