"""Beide Kanäle von gf.produziere bis zur Versandgrenze. Ausgetauscht sind nur Textmodell, Stimme, Bilddownload,
Remotion-Prozess, Bildmodell und Plattform. Alle Texte und das Ereignis sind erfunden. Aufruf über tools/gf_offline.py."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, demopruefung, elevenlabs, gehirn, gf, kritiker_check, looks, medien, post, remotion_echoes, team, tryai_tricks

TAG = "2026-12-28"
NAME = "Eldham Mill Fire"
SAETZE = ["The Eldham Mill Fire started in the drying room on a cold night in 1889.",
          "The mill record lists forty looms burned in the fire.",
          "A watchman rang the bell twice before the roof fell in.",
          "The nearest pump stood two miles away and its hose was frozen.",
          "Workers carried water from the canal in leather buckets until dawn.",
          "The owner had cancelled the insurance in the spring of 1889.",
          "The inspector found an oil lamp under the main staircase.",
          "The cause of the fire was never established by the inquiry."]
ARTIKEL = (NAME, " ".join(SAETZE * 2), "https://example.invalid/eldham")
ECHOES = ["The mill record lists forty burned looms.", "It is a cold night in 1889 and the drying room is on fire.",
          "A watchman rings the bell twice before the roof falls in.", "The nearest pump stands two miles away.",
          "Its hose is frozen solid.", "Workers carry water from the canal in leather buckets until dawn.",
          "Then the inspector finds an oil lamp under the main staircase.",
          "But the inquiry never established the cause.", "Comment LAMP if you would blame the lamp"]
AUFGABE = "Plane heute 45 Minuten ab 17 Uhr für Mathe und Englisch mit Pause."
TRICK = "Zeige Start und Ende jedes Schritts in einer kurzen Tabelle."
A = ("Beginne um 17 Uhr mit den Matheaufgaben und rechne die ersten Beispiele in Ruhe durch. "
     "Nimm dir danach eine Pause und wiederhole deine englischen Wörter. "
     "Höre um Viertel vor sechs auf und packe dann die Bücher wieder ein.")
B = ("| Von | Bis | Aufgabe |\n|---|---|---|\n| 17:00 | 17:20 | Mathe |\n| 17:20 | 17:25 | Pause |\n| 17:25 | 17:45 | Englisch |")
TRYAI = ["Dein Lernplan zeigt endlich die Pause.", "Du willst Mathe lernen und danach noch deine englischen Wörter üben.",
         "Die normale Antwort nennt zwar eine Pause, sagt aber nicht genau wann.", TRICK,
         "Jetzt siehst du die Uhrzeit für jeden einzelnen Schritt.", "Die Pause liegt zwischen Mathe und Englisch.",
         "So weißt du sofort, wann du anfangen und wann du aufhören kannst.", "Kommentiere „PLAN“, wenn du es ausprobierst"]
KRITIKER = set(team.KRITIKER) | {"Kritiker"}
TABELLE = []


class Durchgang(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.zahl = dict.fromkeys(("Text", "Kritik", "Fakten", "Bilder", "Stimme", "Render", "Upload", "Post"), 0)
        self.kritik, self.belege, self.gesprochen, self.rolle = [], [], [], [None]
        self.antworten = {}
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "1", "GITHUB_RUN_ID": "probe", "GITHUB_RUN_ATTEMPT": "1"}))
        self.enterContext(patch.dict(auto.NICHEN["ai-tricks"], themenkarten=False))   # prueft das alte A/B-Format
        nichts = lambda *a, **k: None
        out = self.root / "out"
        for obj, felder in [
                (gf, dict(ROOT=self.root, LOG=self.root / "log", HEUTE=TAG, CI=True, PLAN=self.root / "plan.json", VAULT=self.root,
                          zustand_sichern=nichts)),
                (auto, dict(OUT=out, STATE=self.root / "state.json", llm=self.llm, ROOT=self.root)),
                (gehirn, dict(system_prompt=lambda *a, **k: "")),
                (post, dict(POSTED=self.root / "posted.json", hochladen=self.zaehler("Upload", "lokal"),
                            api=self.zaehler("Post", (201, {"post": {"_id": "probe", "status": "publishing"}})))),
                (team, dict(ruf=self.mit_rolle(team.ruf), themen_wahl=lambda n, c: NAME + ": The mill record lists forty burned looms."
                            if n == "geschichte" else "Lernplan mit Pausen")),
                (medien, dict(wikipedia=lambda s, **k: ARTIKEL, commons=lambda *a, **k: [], musik=nichts, laden=self.laden,
                              artikel_bilder=lambda *a: [dict(url=f"u{i}", titel=f"Eldham {i}", beschreibung="mill fire", jahr=1889,
                                                              lizenz="Public domain", art="frei") for i in range(9)])),
                (remotion_echoes, dict(koordinaten=nichts)),
                (looks, dict(pool=lambda n: ([{"datei": "probe.mp3", "looks": []}], []), ton_pfad=nichts)),
                (elevenlabs, dict(tts=self.tts)), (kritiker_check, dict(_vision=self.sicht, referenz=lambda *a: (None, None))),
                (subprocess, dict(run=self.prozess(subprocess.run)))]:
            self.enterContext(patch.multiple(obj, **felder))
        self.enterContext(patch.dict(sys.modules, {"lernen": types.SimpleNamespace(main=nichts)}))
        self.enterContext(patch("time.sleep", nichts))
        self.enterContext(patch.object(gf.traceback, "print_exc", nichts))
        (self.root / "konten.json").write_text((ROOT / "gf/konten.json").read_text())

    # ---------------------------------------------------------------- externe Grenzen
    def zaehler(self, name, wert):
        def f(*a, **k):
            self.zahl[name] += 1
            return wert
        return f

    def mit_rolle(self, original):
        def ruf(rolle, *a, **k):
            self.rolle[0] = rolle
            try:
                return original(rolle, *a, **k)
            finally:
                self.rolle[0] = None
        return ruf

    def llm(self, prompt, system=None, model="auto", **k):
        rolle = self.rolle[0]
        self.zahl["Text"] += 1
        modell = "kritik-modell" if rolle in KRITIKER else "pruef-modell" if "ruefer" in str(rolle) else "autor-modell"
        if rolle in KRITIKER:
            self.zahl["Kritik"] += 1
            self.kritik.append(prompt)
        if rolle in ("Faktenpruefer", "Ehrlichkeits-Pruefer"):
            self.zahl["Fakten"] += 1
            self.belege.append(prompt)
        wert = self.antworten.get(rolle, self.standard(rolle, prompt, k))
        if callable(wert):
            wert = wert(prompt)
        if isinstance(wert, tuple):
            modell, wert = wert
        auto.LETZTES_MODELL[0] = modell
        auto.GENUTZTE_MODELLE.add(modell)
        return wert if isinstance(wert, str) else json.dumps(wert, ensure_ascii=False)

    def standard(self, rolle, prompt, k):
        if rolle is None:
            return A if prompt == AUFGABE else B if prompt == AUFGABE + "\n\n" + TRICK else {
                "hook": "Mill fire", "jahr": 1889, "beats": [{"art": "foto"}] * len(ECHOES)}
        if rolle == "Rechercheur":
            return {"titel": NAME} if '"titel"' in prompt else {"fakten": SAETZE, "offen": []}
        if rolle == "Autor":
            if "Write 3 DIFFERENT" in prompt:
                return {"varianten": [{"titel": "Eldham", "zeilen": ECHOES, "caption": "Eldham"}] * 3}
            return {"zeilen": TRYAI, "beats": [], "caption": "Lernplan"}
        if rolle in team.KRITIKER:
            return {"scores": [8] * prompt.count('"nr"'), "kritik": []}
        return {"Chefredakteur": {"titel": "Eldham", "zeilen": ECHOES, "caption": "Eldham"}, "Kritiker": {"note": 8, "fixes": []},
                "Faktenpruefer": {"probleme": []}, "Ehrlichkeits-Pruefer": {"probleme": []},
                "Beleg-Pruefer": {"belegt": False, "zitate": []}, "Bild-Regisseur": {"plan": [{"suche": []}] * len(ECHOES)},
                "Bild-Kritiker": {"wahl": []}, "Kreativ-Direktor": {"szenen": []},
                "Ideen-Chef": dict(titel="Lernzeit", hook=["Wann ist", "die Pause?"], prompt_schlecht=AUFGABE, trick=TRICK),
                "Experiment-Richter": dict(beide_erledigt=True, b_klar_besser=True, grund="Uhrzeiten")}[rolle]

    def laden(self, url, ziel):
        import numpy as np
        from PIL import Image
        self.zahl["Bilder"] += 1
        Image.fromarray(np.random.default_rng(self.zahl["Bilder"]).integers(0, 255, (12, 12, 3), dtype="uint8")).resize((240, 240), 0).save(ziel)
        return True

    def tts(self, zeilen, stimme, ordner):
        self.zahl["Stimme"] += 1
        self.gesprochen.append(tuple(zeilen))
        wav, worte = ordner / "stimme.wav", " ".join(zeilen).split()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=450", "-t", "30", str(wav)], check=True)
        return wav, [(i * 28 / len(worte), (i + .9) * 28 / len(worte), w) for i, w in enumerate(worte)]

    def prozess(self, original):
        def run(args, *a, **k):
            if "remotion" not in args:
                return original(args, *a, **k)
            self.zahl["Render"] += 1
            ziel = Path(next(x for x in args if str(x).endswith("video.mp4")))
            original(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=black:size=1080x1920:rate=5", "-i",
                      str(ziel.with_name("voice.mp3")), "-vf", "drawbox=w=540:h=1920:c=white:t=fill:enable='lt(mod(t,2.4),1.2)',"
                      "drawbox=x=700:w=200:h=900:c=gray:t=fill", "-preset", "ultrafast", "-shortest", str(ziel)], check=True)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        return run

    def sicht(self, text, bild, warten):
        return {k: {"ok": True, "text": "Kommentiere PLAN" if k == "P10" else "Mill fire", "warum": "Probe"}
                for k in ("P6", "P7", "P8", "P9", "P10")}, "bild-modell"

    # ---------------------------------------------------------------- Ablauf und Protokoll
    def lauf(self, kanal, eingabe, erwartet, ergebnis):
        os.environ["GF_GEPLANT"] = TAG + ("T09:07:00+01:00" if kanal == "geschichte" else "T10:37:00+01:00")
        try:
            gf.produziere(kanal)
        except SystemExit:
            pass
        z = gf._tag(TAG)[-1]
        grund = str(z.get("fehler") or z.get("post"))
        ist = "simuliert gepostet" if grund.startswith("gepostet") else "ausgelassen" if z["ereignis"] == "video" else "Fehler"
        fassung = "nichts gesprochen"
        if self.gesprochen:
            offen = [n for n, liste in (("Note", self.kritik), ("Beleg", self.belege))
                     if not all(x in liste[-1] for x in self.gesprochen[-1])]
            fassung = "gesprochen ohne " + " und ".join(offen) if offen else "gesprochen = geprüft"
        TABELLE.append((kanal, eingabe, erwartet, grund[:95], fassung,
                        " ".join(f"{k}{v}" for k, v in self.zahl.items()), ist))
        self.assertIn(erwartet, grund)
        self.assertEqual(ist, ergebnis)
        if ergebnis != "simuliert gepostet":   # kein bezahlter Schritt, kein Versand
            self.assertEqual([self.zahl[k] for k in ("Stimme", "Render", "Upload", "Post")], [0] * 4)
            self.assertFalse(post.POSTED.exists())
        return z

    @classmethod
    def tearDownClass(cls):
        print("\n| Kanal | Eingabe | Erwarteter Grund | Tatsächlicher Grund | Fassung | Aufrufe | Ergebnis |\n|---|---|---|---|---|---|---|")
        for z in sorted(TABELLE):
            print("| " + " | ".join(str(x).replace("|", "/") for x in z) + " |")

    def zulaessig(self, kanal):
        self.lauf(kanal, "zulässige Fassung", "gepostet", "simuliert gepostet")
        self.assertEqual([self.zahl[k] for k in ("Stimme", "Render", "Upload", "Post")], [1] * 4)
        for zeile in self.gesprochen[0]:   # genau diese Fassung lag Kritik und Belegprüfung zuletzt vor
            self.assertIn(zeile, self.belege[-1])
            self.assertIn(zeile, self.kritik[-1])
        ordner = next((auto.OUT / kanal).iterdir())
        s = json.loads((ordner / "script.json").read_text(encoding="utf-8"))
        self.assertEqual((tuple(s["zeilen"]), s["stimme"], s["skript_note"]), (self.gesprochen[0], "elevenlabs", 8))
        self.assertFalse({"_belegt", "_bewertet", "_autor"} & s.keys(), "interne Prüfstände nicht speichern")

    def test_echoes_zulaessig(self):
        self.zulaessig("geschichte")

    def test_tryai_zulaessig(self):
        self.zulaessig("ai-tricks")

    def test_echoes_knapp_gesperrt(self):
        self.enterContext(patch.dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True))
        self.antworten["Stil-Kritiker"] = lambda p: {"scores": [7.9] * p.count('"nr"')}
        self.lauf("geschichte", "Notenschnitt 7,975", "skript_note_unter_8", "Fehler")
        self.assertEqual(self.zahl["Bilder"], 0)

    def test_tryai_knapp_gesperrt(self):
        self.enterContext(patch.dict(auto.NICHEN["ai-tricks"], noten_sperre_aktiv=True))
        self.antworten["Kritiker"] = {"note": 7.99, "fixes": []}
        self.lauf("ai-tricks", "Note 7,99", "skript_note_unter_8", "Fehler")

    def test_echoes_ohne_kritiker(self):
        self.enterContext(patch.dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True))
        for name in team.KRITIKER:
            self.antworten[name] = lambda p: ("autor-modell", {"scores": [10] * p.count('"nr"')})
        self.lauf("geschichte", "nur Autorenmodell als Kritiker", "skript_note_fehlt", "Fehler")
        self.assertEqual(self.zahl["Bilder"], 0)

    def test_tryai_ohne_kritiker(self):
        self.enterContext(patch.dict(auto.NICHEN["ai-tricks"], noten_sperre_aktiv=True))
        self.antworten["Kritiker"] = ("autor-modell", {"note": 10})
        self.lauf("ai-tricks", "nur Autorenmodell als Kritiker", "skript_note_fehlt", "Fehler")

    def test_echoes_nachtraegliche_aenderung(self):
        original = team.bildregie

        def aendern(d, *a):
            d["zeilen"][2] = "Ghosts ring the bell."
            return original(d, *a)
        with patch.object(team, "bildregie", aendern):
            self.lauf("geschichte", "Zeile nach Endprüfung geändert", "Text nach Endprüfung geändert", "ausgelassen")

    def test_tryai_nachtraegliche_aenderung(self):
        original, rufe = looks.skript_ehrlich, []

        def aendern(zeilen, *a):
            rufe.append(1)
            if len(rufe) == 2:   # nach Note und Beleg, vor der Stimme
                zeilen[1] = "Alle nutzen das schon."
            return original(zeilen, *a)
        with patch.object(looks, "skript_ehrlich", aendern):
            self.lauf("ai-tricks", "Zeile nach Endprüfung geändert", "Text nach Endprüfung geändert", "ausgelassen")

    def test_echoes_leere_faktenpruefung(self):
        self.antworten["Faktenpruefer"] = {}
        self.lauf("geschichte", "Faktenprüfung antwortet {}", "Faktenprüfung ohne gültige Antwort", "Fehler")

    def test_echoes_neuer_schluss_wird_mitgeprueft(self):
        self.enterContext(patch.dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True))
        self.antworten["Chefredakteur"] = {"titel": "Eldham", "zeilen": [*ECHOES[:-1], "What do you think happened there?"]}
        self.antworten["Autor"] = lambda p: {"zeile": ECHOES[-1]} if "HARD RULE" in p else self.standard("Autor", p, {})
        self.antworten["Stil-Kritiker"] = lambda p: {"scores": [7] * p.count('"nr"')}
        self.lauf("geschichte", "Schlusszeile nach Faktenprüfung neu", "skript_note_unter_8", "Fehler")
        self.assertEqual(self.zahl["Fakten"], 4)   # zwei Versuche, je Fassung vor und nach dem neuen Schluss
        self.assertIn(ECHOES[-1], self.belege[-1])

    def test_tryai_gleichstand_und_fehlender_nachweis(self):
        self.antworten["Experiment-Richter"] = dict(beide_erledigt=True, b_klar_besser=False, grund="gleich")
        self.lauf("ai-tricks", "Trick ohne klaren Vorteil", "kein Trick-Experiment mit klarem Gewinner", "Fehler")
        self.assertEqual(self.zahl["Kritik"], 0)

    def test_tryai_unbelegter_sprechertext(self):
        self.antworten["Ehrlichkeits-Pruefer"] = {"probleme": [{"zeile": 5, "warum": "steht in keiner Antwort"}]}
        self.lauf("ai-tricks", "Aussage steht in keiner Antwort", "nicht durch die Antworten belegt", "ausgelassen")
