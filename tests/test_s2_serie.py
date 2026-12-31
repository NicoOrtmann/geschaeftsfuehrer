"""S2 13.12.: Serien-Gedaechtnis, Hook-Bibliothek/Rotation, Domaenen-/Familien-Sperre, Doppel-Hook-Sperre, Lernzuordnung.
Echte alte posted.json-Eintraege (Hooks 09.-13.12.) als Daten; Zustandsdateien nur im Temp-Ordner."""
import datetime
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
GF = pathlib.Path(__file__).resolve().parents[1] / "gf"
sys.path.insert(0, str(GF))
sys.modules.setdefault("lernen", types.SimpleNamespace(main=lambda: None))
sys.stdout.reconfigure(encoding="utf-8")

import auto  # noqa: E402
import gehirn  # noqa: E402
import kritiker_check  # noqa: E402
import serie  # noqa: E402
import team  # noqa: E402

ECHT = sorted((GF / "out").glob("*/*/video.mp4"))

TRYAI_ALT = ["Hör auf, ChatGPT so zu fragen!", "Dieser eine Zusatz rettet deine Lernwoche.",
             "ChatGPT erklärt dir alles zu kompliziert?", "Hör auf, ChatGPT so zu fragen!",
             "Hör auf, ChatGPT so nach Erklärungen zu fragen.", "Nie wieder ChatGPT-Textwüsten: Nutze diesen Befehl.",
             "Schluss mit nutzlosen Lernplänen für Mathe!", "Dieser 8-Wort-Trick macht jede Erklärung sofort verständlich."]
ECHOES_ALT = ["In 1923, the first dial painter died after her jaw fell away from her skull.",
              "In 565, a water beast dragged a man underwater.", "129 men frozen in Arctic ice, bodies with cut marks.",
              "They say the last horseback bank robbery in Washington happened here.",
              "Her plane vanished over the Pacific on July 2, 1937.", "A victim is found in a room locked from the inside.",
              "113 throats were ripped out by a forest beast."]


def posted_aus(hooks, konto, themen=None):
    """posted.json im alten Format (ohne S2-Felder), wie es am 13.12. im Repo steht."""
    p = {}
    for i, h in enumerate(hooks):
        p[f"out/{konto}/2026-12-{10 + i // 3:02d}_{i}"] = {"konto": konto, "zeit": f"2026-12-{10 + i // 3:02d}T{8 + i:02d}:00",
                                                     "titel": f"T{i}", "hook": h, "thema": (themen or [""] * 99)[i],
                                                     "quelle": "", "status_s1": "gepostet"}
    return p


class Klassifikator(unittest.TestCase):
    def test_typen(self):
        f = serie.mechanismus
        self.assertEqual(f("Hör auf, ChatGPT so zu fragen!"), "warnung")
        self.assertEqual(f("Nie wieder ChatGPT-Textwüsten: Nutze diesen Befehl."), "warnung")
        self.assertEqual(f("ChatGPT erklärt dir alles zu kompliziert?"), "frage")
        self.assertEqual(f("Dieser 8-Wort-Trick macht jede Erklärung sofort verständlich."), "zahl")
        self.assertEqual(f("Dieser eine Zusatz rettet deine Lernwoche."), "geheimnis")
        self.assertEqual(f("Nobody knows who sent the letter"), "geheimnis")
        # Review 13.12.: keine Teilwort-/Fuellwort-Treffer mehr
        self.assertEqual(f("The iconic plague mask never existed during the Black Death."), "ergebnis")
        self.assertEqual(f("He still waits at the door"), "ergebnis")
        self.assertEqual(f("In 1923 this village lost 113 people."), "zahl")
        self.assertEqual(f("113 throats were ripped out by a forest beast."), "zahl")
        self.assertEqual(f("POV: du fragst ChatGPT nach einem Lernplan"), "pov")
        self.assertEqual(f("3 Prompts, die dir Stunden sparen - Nr. 3 ist absurd"), "liste")
        self.assertEqual(f("The police report from 1917 lists one strange detail."), "beleg")
        self.assertEqual(f("KI lügt dich beim Berlin-Trip an"), "ergebnis")

    def test_domaene_und_familie(self):
        self.assertEqual(serie.domaene("Lernplan für Mathe in 1 Woche"), "lernen")
        self.assertEqual(serie.domaene("Bewerbung schreiben", "Anschreiben"), "schreiben")
        self.assertEqual(serie.familie("Beast of Gévaudan: 113 people slaughtered by a beast"), "kreatur")
        self.assertEqual(serie.familie("Mary Celeste: ship found adrift, crew missing on the sea"), "see")
        self.assertIsNone(serie.familie("Lizzie Borden: the relationship"))      # nicht ship
        self.assertNotEqual(serie.familie("Steel Pier collapse"), "kreatur")      # nicht eel


class Gedaechtnis(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(serie, "ROOT", self.d))
        self.enterContext(patch.object(serie, "ENTWUERFE", self.d / "entwuerfe.json"))
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "1"}))

    def schreibe(self, p):
        (self.d / "posted.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")

    def test_alte_eintraege_nachklassifiziert_und_neustart_gleich(self):
        self.schreibe(posted_aus(TRYAI_ALT, "tryai"))
        g1 = serie.gedaechtnis("tryai")
        self.assertEqual(len(g1), 8)
        self.assertTrue(all(e["nachklassifiziert"] for e in g1))
        importlib.reload(serie)   # Neustart: alles kommt aus posted.json, nichts aus dem Prozessspeicher
        serie.ROOT, serie.ENTWUERFE = self.d, self.d / "entwuerfe.json"
        self.assertEqual(serie.gedaechtnis("tryai"), g1)

    def test_n_15_und_reihenfolge(self):
        self.schreibe(posted_aus(TRYAI_ALT * 3, "tryai"))
        g = serie.gedaechtnis("tryai")
        self.assertEqual(len(g), 15)
        self.assertEqual(g, sorted(g, key=lambda e: e["zeit"]))

    def test_rotation_sperrt_letzte_drei_und_echoes_zahlquote(self):
        self.enterContext(patch.object(serie, "FRIST_H", 10**6))   # feste Daten: hier zählt nur die Anzahl
        self.schreibe(posted_aus(TRYAI_ALT, "tryai") | posted_aus(ECHOES_ALT, "neu"))
        erlaubt, gesperrt = serie.mechanismus_plan("ai-tricks", serie.gedaechtnis("tryai"))
        self.assertEqual(set(gesperrt), {"warnung", "zahl"})
        self.assertNotIn("warnung", erlaubt)
        erlaubt, gesperrt = serie.mechanismus_plan("geschichte", serie.gedaechtnis("neu"))
        self.assertIn("zahl", gesperrt)   # 4 von 7 Zahl-Hooks > 25 %
        self.assertEqual(len(erlaubt) + len(gesperrt), 8)

    def test_konstruierter_doppel_hook_wird_gesperrt(self):
        self.enterContext(patch.object(serie, "FRIST_H", 10**6))   # feste Daten: hier zählt nur die Anzahl
        self.schreibe(posted_aus(TRYAI_ALT, "tryai"))
        frueher = serie.gedaechtnis("tryai")
        g = serie.sperren("ai-tricks", {"hook": "Hör auf, ChatGPT so zu fragen!", "thema": "neu", "domaene": "kreativ"}, frueher)
        self.assertTrue(any("Jaccard" in x for x in g), g)
        self.assertTrue(any("Mechanismus 'warnung'" in x for x in g), g)
        frei = serie.sperren("ai-tricks", {"hook": "POV: du bittest ChatGPT um Geschenkideen", "thema": "Geschenke",
                                           "domaene": "kreativ"}, frueher)
        self.assertEqual(frei, [])

    def test_codex_gleicher_hook_beim_neuntjuengsten_post(self):
        hooks = ["Gleicher Einstieg mit Lernplan"] + [f"POV: voellig anderer Einstieg Nummer {w}" for w in
                                                       ("eins", "zwei", "drei", "vier", "fuenf", "sechs", "sieben", "acht")]
        self.schreibe(posted_aus(hooks, "tryai", ["thema alt"] + [f"anders {i}" for i in range(8)]))
        frueher = serie.gedaechtnis("tryai")
        self.assertEqual(frueher[-9]["hook"], "Gleicher Einstieg mit Lernplan")
        g = serie.sperren("ai-tricks", {"hook": "Gleicher Einstieg mit Lernplan", "thema": "neu", "domaene": "kreativ",
                                        "mechanismus": "ergebnis"}, frueher)
        self.assertTrue(any("Jaccard" in x for x in g), g)

    def test_domaene_letzte_fuenf_und_familie_letzte_zwei(self):
        self.enterContext(patch.object(serie, "FRIST_H", 10**6))   # feste Daten: hier zählt nur die Anzahl
        self.schreibe(posted_aus(TRYAI_ALT, "tryai", ["lernplan"] * 8) | posted_aus(ECHOES_ALT, "neu"))
        g = serie.sperren("ai-tricks", {"hook": "POV: x", "thema": "y", "domaene": "lernen"}, serie.gedaechtnis("tryai"))
        self.assertTrue(any("Domaene 'lernen'" in x for x in g), g)
        frueher = serie.gedaechtnis("neu")
        fam = frueher[-1]["familie"]
        self.assertIsNotNone(fam)
        # Review 13.12.: Familie sperrt nicht mehr nach dem Bau, sondern rotiert bei der Themenwahl (mit Ausweg)
        self.assertEqual(serie.sperren("geschichte", {"hook": "POV: x", "thema": "y", "familie": fam}, frueher), [])

    def test_entwuerfe_nur_im_trockenlauf(self):
        self.schreibe(posted_aus(TRYAI_ALT[:2], "tryai"))
        with patch.dict(os.environ, {"GF_POSTEN": "1"}):
            self.assertFalse(serie.entwurf_merken("a", {"konto": "tryai", "zeit": "2026-12-14T00:00", "hook": "POV: x"}))
            self.assertFalse((self.d / "entwuerfe.json").exists())
        with patch.dict(os.environ, {"GF_POSTEN": "0"}):
            self.assertTrue(serie.entwurf_merken("a", {"konto": "tryai", "zeit": "2026-12-14T00:00", "hook": "POV: x"}))
            self.assertEqual(serie.gedaechtnis("tryai")[-1]["mechanismus"], "pov")
        with patch.dict(os.environ, {"GF_POSTEN": "1"}):
            self.assertEqual(len(serie.gedaechtnis("tryai")), 2)   # Produktion sieht keine Entwuerfe


@unittest.skipUnless(ECHT, "braucht ein lokal gerendertes Referenzvideo in gf/out")
class DoppelHookTrockenlauf(unittest.TestCase):
    """gf.entwurf_merken: zweiter Entwurf mit gleichem Hook/Frame 0 wird wie vor einem Upload gesperrt."""

    def test_zweiter_gleicher_entwurf_gesperrt(self):
        import gf
        d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        (d / "posted.json").write_text("{}", encoding="utf-8")
        self.enterContext(patch.object(serie, "ROOT", d))
        self.enterContext(patch.object(serie, "ENTWUERFE", d / "entwuerfe.json"))
        self.enterContext(patch.dict(os.environ, {"GF_POSTEN": "0"}))
        for name in ("e1", "e2"):
            o = d / name
            o.mkdir()
            shutil.copy(ECHT[0], o / "video.mp4")
            (o / "script.json").write_text(json.dumps({"titel": "Gleich", "thema": "Lernplan mit Zeiten",
                                                       "zeilen": ["POV: du fragst nach einem Lernplan", "x"],
                                                       "mechanismus": "pov"}), encoding="utf-8")
        self.assertEqual(gf.poste("ai-tricks", d / "e1"), "Posten aus (GF_POSTEN=0), Entwurf gemerkt")
        r = gf.poste("ai-tricks", d / "e2")
        self.assertIn("Entwurf gesperrt (hart)", r)
        self.assertIn("Frame 0", r)
        self.assertEqual(json.loads((d / "posted.json").read_text(encoding="utf-8")), {})


@unittest.skipUnless(ECHT, "braucht ein lokal gerendertes Referenzvideo in gf/out")
class Frame0Vielfalt(unittest.TestCase):
    def test_kontaktbogen_und_hinweis_ohne_notenwirkung(self):
        import subprocess
        d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(kritiker_check, "ARCHIV", d / "archiv"))
        for i, v in enumerate(ECHT[:3]):
            a = d / "archiv" / f"2026-12-1{i}_x{i}"
            a.mkdir(parents=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(v), "-frames:v", "1", str(a / "frame0.jpg")], check=True)
            (a / "meta.json").write_text(json.dumps({"nische": "ai-tricks", "gebaut": f"2026-12-1{i} 10:00"}), encoding="utf-8")
        o = d / "neu"
        o.mkdir()
        shutil.copy(ECHT[0], o / "video.mp4")
        self.assertEqual(len(kritiker_check.letzte_frame0("ai-tricks")), 3)
        # Codex 13.12.: Entwurf (Datei-Zeit) und Archiv ('gebaut') gemeinsam chronologisch - neuester Entwurf zuletzt
        e = d / "out" / "ai-tricks" / "entwurf" / "archiv"
        e.mkdir(parents=True)
        shutil.copy(d / "archiv" / "2026-12-10_x0" / "frame0.jpg", e / "frame0.jpg")
        with patch.object(auto, "OUT", d / "out"), patch.dict(os.environ, {"GF_POSTEN": "0"}):
            self.assertEqual(kritiker_check.letzte_frame0("ai-tricks")[-1], e / "frame0.jpg")
        with patch.object(kritiker_check, "_vision", return_value=({"wiederholung": True, "aehnlich_zu": 1, "warum": "gleiches Bild"}, "m")):
            v = kritiker_check.vielfalt(o, "ai-tricks")
        self.assertTrue(v["wiederholung"])
        self.assertEqual(v["verglichen"], 3)
        self.assertTrue((o / "_frame0_bogen.jpg").exists())


class HookErzwingen(unittest.TestCase):
    def setUp(self):
        team.HOOK_PLAN[0], team.HOOK_PLAN[1] = ["pov", "liste"], ["warnung", "geheimnis", "frage"]

    def test_gesperrter_hook_wird_umgebaut(self):
        with patch.object(team, "ruf", return_value={"zeile": "POV: du fragst ChatGPT nach Geschenkideen"}) as r:
            d = team.hook_erzwingen({"zeilen": ["Hör auf, ChatGPT so zu fragen!", "b"]}, "ai-tricks", {"sprache": "de"})
        self.assertEqual(d["mechanismus"], "pov")
        self.assertEqual(r.call_count, 1)

    def test_bleibt_gesperrt_harte_sperre(self):
        with patch.object(team, "ruf", return_value={"zeile": "Hör auf damit!"}) as r:
            with self.assertRaises(kritiker_check.HarteSperre):
                team.hook_erzwingen({"zeilen": ["Hör auf, ChatGPT so zu fragen!", "b"]}, "ai-tricks", {"sprache": "de"})
        self.assertEqual(r.call_count, 4)


class FamilienRotation(unittest.TestCase):
    """themen_wahl ueberspringt Themen der gesperrten Familie, nimmt aber eines, wenn sonst nichts da ist."""

    def setUp(self):
        d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.themen = d / "themen.json"
        self.enterContext(patch.object(gehirn, "THEMEN", self.themen))
        team.BISHER.clear()
        team.FAMILIEN_GESPERRT.clear()
        team.FAMILIEN_GESPERRT.add("kreatur")

    def lauf(self, offen):
        self.themen.write_text(json.dumps({"geschichte": {"offen": offen, "erledigt": []}}), encoding="utf-8")
        with patch.object(team, "ruf", return_value={"wahl": 0}), \
                patch.object(auto, "llm", side_effect=RuntimeError("kein Netz im Test")):
            return team.themen_wahl("geschichte", dict(auto.NICHEN["geschichte"], _nische="geschichte"))

    def test_gesperrte_familie_uebersprungen(self):
        t = self.lauf(["Beast of Gevaudan: a beast attacked villagers", "Halifax Explosion: a blast levelled a district",
                       "MV Joyita: a ship found adrift", "Hinterkaifeck murders: six killed"])
        self.assertNotIn("Beast", t)
        offen = json.loads(self.themen.read_text(encoding="utf-8"))["geschichte"]["offen"]
        self.assertIn("Beast of Gevaudan: a beast attacked villagers", offen)

    def test_nur_gesperrte_familie_da_dann_trotzdem(self):
        self.assertIn("Beast", self.lauf(["Beast of Gevaudan: a beast attacked villagers"]))


class TryAIDemo(unittest.TestCase):
    def test_demo_muss_sichtbar_sein(self):
        import tryai_tricks
        self.assertFalse(tryai_tricks.demo_sichtbar("**Summary:** Photosynthesis converts sunlight, water and CO2 into sugar.",
                                                    "Photosynthese: Umwandlung von Sonnenlicht, Wasser und CO2 zu Zucker.")[0])
        lang = "Hier ist ein Lernplan: Montag Vokabeln, Dienstag Grammatik, Mittwoch Hoeren, Donnerstag Lesen. " * 3
        self.assertFalse(tryai_tricks.demo_sichtbar(lang, lang + " Viel Erfolg!")[0])
        self.assertTrue(tryai_tricks.demo_sichtbar(lang, "| Tag | Zeit | Aufgabe |\n| Mo | 17:00-17:30 | 20 Vokabeln |\n"
                                                         "| Di | 17:00-17:30 | Grammatik Kapitel 3 |")[0])

    def test_gleiche_sprache(self):
        import tryai_tricks
        en = "Here is your plan: on Monday you learn the vocabulary, on Tuesday you do the grammar and on Wednesday you listen. " * 2
        de = "| Tag | Aufgabe |\n| Mo | Vokabeln lernen mit der App und dann eine Pause |\n| Di | Grammatik und ein kurzer Test |"
        self.assertFalse(tryai_tricks.demo_sichtbar(en, de)[0])

    def test_domaene_einmal_bestimmt_und_uebernommen(self):
        import gf
        self.assertIsNone(gf.serie_felder({"domaene": None, "zeilen": ["POV: x"], "thema": "Text schreiben"})["domaene"])
        self.assertEqual(gf.serie_felder({"zeilen": ["POV: x"], "thema": "Lernplan"})["domaene"], "lernen")


class Lernen(unittest.TestCase):
    def setUp(self):
        sys.modules.pop("lernen", None)
        import lernen
        self.lernen = importlib.reload(lernen)

    def tearDown(self):
        sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)

    def test_zuordnung_ueber_latepostid(self):
        L = self.lernen
        posted = {"out/ai-tricks/x": {"konto": "tryai", "hook": "POV: x", "titel": "X", "antwort": {"_id": "post-1"}}}
        analytics = [{"_id": "analytics-9", "latePostId": "post-1", "content": "cap", "publishedAt": "2026-12-01T10:00:00Z",
                      "platforms": [{"accountId": "a", "accountUsername": "tryai"}],
                      "analytics": {"views": 400, "completionRate": 0.3, "videoDurationSeconds": 30}}]
        with patch.object(L.post, "POSTED", pathlib.Path(tempfile.mkdtemp()) / "p.json") as pp, \
                patch.object(L, "holen", return_value=analytics):
            pp.write_text(json.dumps(posted), encoding="utf-8")
            z = L.zeilen()
        self.assertTrue(z[0]["eigen"])
        self.assertEqual(z[0]["titel"], "X")
        self.assertEqual(z[0]["abschluss"], 0.3)

    def test_rang_views_und_abschluss(self):
        L = self.lernen
        viral_weg = {"views": 5000, "abschluss": 0.02, "datum": "2026-12-01"}
        gut = {"views": 2000, "abschluss": 0.55, "datum": "2026-12-01"}
        self.assertEqual(L.sortiert([viral_weg, gut])[0]["views"], 2000)

    def test_regeln_und_topflop_erst_ab_acht_reifen(self):
        L = self.lernen
        alt = (datetime.date.today() - datetime.timedelta(days=5)).isoformat()
        frisch = datetime.date.today().isoformat()
        liste = [{"views": 100 + i, "datum": alt} for i in range(7)] + [{"views": 999, "datum": frisch}]
        self.assertEqual(len(L.reif(liste)), 7)
        self.assertLess(len(L.reif(liste)), L.MIN_REIF)


class Rollen(unittest.TestCase):
    def test_topflop_nur_fuer_autor_und_themen(self):
        g = {"ai-tricks": {"lage": "REAL NUMBERS", "top": ["TOPHOOK"], "flop": ["FLOPHOOK"]}}
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "gewinner.json").write_text(json.dumps(g), encoding="utf-8")
        with patch.object(gehirn, "ROOT", d):
            cfg = dict(auto.NICHEN["ai-tricks"], _nische="ai-tricks")
            self.assertNotIn("TOPHOOK", gehirn.system_prompt("ai-tricks", cfg))
            self.assertIn("REAL NUMBERS", gehirn.system_prompt("ai-tricks", cfg))
            self.assertIn("TOPHOOK", gehirn.system_prompt("ai-tricks", cfg, vorbilder=True))
        self.assertIn("Autor", gehirn.VORBILD_ROLLEN)
        self.assertNotIn("Faktenpruefer", gehirn.VORBILD_ROLLEN)

    def test_keine_festen_beispiel_hooks_mehr(self):
        t = (GF / "tryai_tricks.py").read_text(encoding="utf-8") + (GF / "nischen.json").read_text(encoding="utf-8")
        for alt in ("Sag das NIEMALS zu ChatGPT", "Diese eine Zeile macht ChatGPT zehnmal besser", "Hoer auf, so zu fragen",
                    "In 1518, a whole town danced itself to death"):
            self.assertNotIn(alt, t)


if __name__ == "__main__":
    unittest.main(verbosity=1)
