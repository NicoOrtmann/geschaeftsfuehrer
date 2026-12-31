"""Nur synthetische Daten im Netzwerk-gesperrten Runner, keine Konten."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))

KANAL = "ai-tricks"
HOOK = "Wo steht die Kundennummer?"
CTA = "Kommentiere MAIL"
ZEILEN = [HOOK, "Du willst deinen Vertrag kündigen und brauchst einen kurzen Brief.",
          "Gib den Namen und deine Kundennummer direkt in den Auftrag ein.",
          "Lass die vollständige Nummer in einer eigenen Zeile stehen.",
          "Keine Lücken mehr.",
          "Vergleiche den Brief am Ende noch einmal mit deinem Original.",
          "Prüfe vor allem die Nummer und deinen Namen.", CTA]
A = ("Ich bitte darum, dass Sie den Vertrag zum nächsten Zeitpunkt beenden. "
     "Für eine kurze Bestätigung der Kündigung und einen Hinweis auf das Datum wäre ich dankbar. "
     "Sie finden meine Angaben am Ende dieses Schreibens. Viele Grüße, Beispiel, Nummer 123.")
B = "Kundennummer 123. Ich kündige fristgerecht. Bitte bestätigen Sie den Eingang. Mit freundlichen Grüßen, Beispiel."


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True, timeout=30)


class Desktop(unittest.TestCase):
    def setUp(self):
        if not (getattr(sys, "offline_guard", False) and ROOT.name.startswith("reg-")
                and ROOT == Path.cwd() and os.environ.get("GITHUB_ACTIONS") == "false"):
            self.fail("Nur über tools/gf_offline.py desktop_integration")
        import gf, auto, team, kritiker_video, post, tonabnahme, looks, tryai_tricks, tryai_studio, elevenlabs
        self.gf, self.auto, self.post, self.ton, self.team = gf, auto, post, tonabnahme, team
        self.fmt = "neon_klassik" if self._testMethodName.endswith("klassik") else next(
            f for f in tryai_studio.FORMATE if f != "neon_klassik")
        self.tag = gf.HEUTE
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "1", "GITHUB_RUN_ID": self.fmt}))
        os.environ["GF_GEPLANT"] = datetime.fromisoformat(self.tag+"T10:37").replace(
            tzinfo=gf.termine.BERLIN).isoformat()
        self.enterContext(patch.dict(sys.modules, {"lernen": types.SimpleNamespace(main=lambda: None)}))
        self.enterContext(patch.dict(auto.NICHEN[KANAL], {"noten_sperre_aktiv": True, "nur_elevenlabs": True,
                                                         "elevenlabs": {"voice_id": "nur-test"},
                                                         "themenkarten": False}))   # prueft das alte A/B-Format
        # Einzig die isolierte Kopie enthält Testdaten. Eigene Versuchsreihe je Variante.
        self.assertEqual(post.POSTED.parent, ROOT / "gf")
        post.POSTED.write_text("{}")
        self.enterContext(patch.object(gf, "LOG", ROOT / self.fmt))
        if self.fmt == "neon_klassik":
            # Mit S3-Looks führt der produktive Router immer zu Studio. Alte Konfiguration nachstellen.
            cfg = looks.registry()
            cfg["aktiv"][KANAL] = False
            datei = ROOT / "klassik.json"
            datei.write_text(json.dumps(cfg))
            self.enterContext(patch.object(looks, "REGISTRY", datei))
        self.enterContext(patch.object(tryai_studio, "format_waehlen", return_value=self.fmt))
        self.enterContext(patch.object(team, "themen_wahl", return_value="Vertragsbrief für den Test"))
        self.enterContext(patch.object(team, "ruf", side_effect=self.modell))
        self.enterContext(patch.object(auto, "llm", side_effect=lambda prompt, **kw: self.b if "\n\n" in prompt else A))
        self.enterContext(patch.object(elevenlabs, "tts", side_effect=self.stimme))
        self.enterContext(patch.object(time, "sleep", side_effect=AssertionError("kein Warten")))
        def vision(*args):
            kritiker_video.LETZTES_MODELL[0] = "test-vision"
            return json.dumps({f"P{i}": {"ok": True, "text": HOOK if i == 6 else CTA} for i in range(6, 11)})
        self.enterContext(patch.object(kritiker_video, "_gemini", side_effect=vision))
        self.enterContext(patch.object(kritiker_video, "_freellm", side_effect=AssertionError))
        self.render = self.enterContext(patch.object(tryai_tricks if self.fmt == "neon_klassik" else tryai_studio,
                                                     "render", side_effect=self.bild))
        self.upload = self.enterContext(patch.object(post, "hochladen", side_effect=self.transport))
        self.api = self.enterContext(patch.object(post, "api", return_value=(200, {"_id": "test-intern"})))

    def modell(self, rolle, *args, **kw):
        self.team.ROLLEN_LOG.append({"model": rolle})
        self.auto.GENUTZTE_MODELLE.add(rolle)
        return {
            "Ideen-Chef": dict(titel=self.fmt, prompt_schlecht="Kündige den Vertrag für Beispiel, Nummer 123.",
                               trick="Nenne meine Kundennummer in einer eigenen Zeile.", hook=["Wo steht", "die Nummer?"]),
            "Experiment-Richter": dict(beide_erledigt=True, b_klar_besser=True),
            "Autor": dict(zeilen=ZEILEN.copy(), beats=[]),
            "Kritiker": dict(note=9, fixes=[]),
            "Ehrlichkeits-Pruefer": dict(probleme=[]),
            "Kreativ-Direktor": dict(szenen=[dict(art="titel", zeile1=HOOK), dict(art="vorher_nachher")]),
        }[rolle]

    def stimme(self, zeilen, cfg, ordner):
        wav = ordner / "probe.wav"
        ff("-f", "lavfi", "-i", "sine=frequency=440:duration=21", str(wav))
        worte = " ".join(zeilen).split()
        d = 20 / len(worte)
        return wav, [(i*d, (i+1)*d, w) for i, w in enumerate(worte)]

    def bild(self, ordner, plan, *args, **kw):
        self.ordner = ordner
        if self.fmt == "neon_klassik":
            self.assertEqual(args[1], B)
        else:
            self.assertEqual(plan["szenen"][1]["nachher"], B)
        video, voice = ordner / "video.mp4", ordner / "voice.mp3"
        ff("-f", "lavfi", "-i", "testsrc2=size=270x480:rate=5:duration=21", "-i", str(voice),
           "-vf", "negate=enable='lt(mod(t,2),1)',scale=1080:1920", "-threads", "2", "-preset", "ultrafast",
           "-c:v", "libx264", str(video))
        (ordner / "props.json").write_text(json.dumps({"hook": HOOK}))
        self.video = video.read_bytes()
        cfg = self.auto.NICHEN[KANAL]
        eintrag = dict(abgenommen=True, zeit=os.environ["GF_GEPLANT"], kanal=KANAL, motor="elevenlabs",
                       profil=self.ton.profil("elevenlabs", cfg), stimme_sha256=hashlib.sha256(voice.read_bytes()).hexdigest(),
                       ton_sha256=self.ton.tonspur(video), stimmprobe="0s Testsignal", pausen="2s Test",
                       untertitel="3s Test", demo_oder_bildquelle="Testbild", schluss="20s Test")
        self.ton.REGISTER.write_text(json.dumps({hashlib.sha256(self.video).hexdigest(): eintrag}))

    def transport(self, video):
        self.assertEqual(video, self.video)
        self.assertEqual(next(iter(json.loads(self.post.POSTED.read_text(encoding="utf-8")).values()))["status_s1"],
                         "upload_laeuft")
        return "nur-test"

    def ablauf(self):
        self.b = B.replace("123", "[Deine Kundennummer]")
        self.gf.produziere(KANAL)
        self.assertIn("offene Felder", self.gf._tag(self.tag)[-1]["post"])
        self.render.assert_not_called()
        self.upload.assert_not_called()
        self.api.assert_not_called()
        self.b = B
        os.environ["GITHUB_RUN_ATTEMPT"] = "2"
        self.gf.produziere(KANAL)
        event = self.gf._tag(self.tag)[-1]
        self.assertTrue(event["qc"] and not event["sperrt"], event)
        self.assertGreaterEqual(event["note"], 8)
        self.assertTrue(event["post"].startswith("gepostet"), event)
        self.upload.assert_called_once_with(self.video)
        self.api.assert_called_once()
        plan = self.gf.termine.tagesplan(self.tag)
        self.assertIn(event["termin_id"], plan)
        self.assertEqual(event["termin_id"], list(plan)[1])
        self.assertEqual(event["versuch"], 1)
        self.assertEqual(self.gf.termine.bilanz(plan, self.gf._tag(self.tag))["versuche"], 2)
        self.assertTrue(self.ton.geprueft(self.ordner, KANAL))
        print(f"PASS {self.fmt}: Termin {event['termin_id']}, Demo-Widerspruch vor Render gesperrt, "
              "Messung und QC aktiv, Tonbeleg und Marker vor simuliertem Upload bestätigt.")
        self.assertEqual(self.gf.termine.bilanz(plan, [event])["regulaer"]["gemeldet"], 1)
        os.environ.pop("GF_GEPLANT")
        ohne = dict(event, **self.gf.laufdaten(KANAL, 1))
        self.assertEqual(self.gf.termine.bilanz(plan, [ohne])["unzugeordnet"], 1)
        self.assertIn("Duplikat", self.gf.poste(KANAL, self.ordner))
        self.post.POSTED.write_text("{}")
        datei = self.ordner / "script.json"
        s = json.loads(datei.read_text(encoding="utf8"))
        for andere in (dict(stimme="unbekannt"), dict(stimme="edge", ausweichstimme=None),
                       dict(ausweichstimme="skript_note_unter_8")):
            datei.write_text(json.dumps(s | andere))
            self.assertIn("Stimmprofil", self.gf.poste(KANAL, self.ordner))
        datei.write_text(json.dumps(s))
        (self.ordner / "voice.mp3").write_bytes(b"geaendert")
        self.assertIn("Stimmprofil", self.gf.poste(KANAL, self.ordner))
        self.upload.assert_called_once()
        self.api.assert_called_once()
        print(f"PASS {self.fmt}: Duplikat, unbekannter Motor, stiller Ersatz, Ersatzgrund und "
              "veränderte Tondatei ohne weitere Übergabe. Ohne Dispatch keine Zuordnung.")

    def test_klassik(self):
        self.ablauf()

    def test_studio(self):
        self.ablauf()
