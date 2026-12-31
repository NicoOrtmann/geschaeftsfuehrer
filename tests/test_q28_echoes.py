"""Echoes: Einstiegsregel, gültige Faktenprüfung und Bindung der Endfassung. Synthetische Texte, keine Anfragen."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, gehirn, kritiker_check, serie, stimmen, team

CFG = {"sprache": "en", "quelle": "wikipedia"}
TITEL = "Harbour Fire"
SATZ = "The fire at the harbour destroyed forty wooden ships in one night in 1889."
QUELLE = team.quelle_bauen(TITEL, "url", [SATZ], [(SATZ, SATZ)], [], SATZ + " The mayor kept a diary about the fire.")
ZEILEN = ["Why did forty ships burn at the harbour?", "It is one night in 1889.", "The mayor writes it down.", "Comment FIRE if you saw it"]


def post(mechanismus):
    return dict(mechanismus=mechanismus, familie="see", domaene=None)


class Rotation(unittest.TestCase):
    def plan(self, kanal, letzte):
        with patch.object(team, "HOOK_PLAN", [None, []]), patch.object(serie, "gedaechtnis", return_value=[post(m) for m in letzte]):
            team.gedaechtnis_laden(kanal)
            return team.HOOK_PLAN

    def test_belegbare_typen_vor_befehl_und_aufzaehlung(self):
        # Stand der letzten Posts vom 12. bis 17.12., eingefroren, weil seither nichts erschien.
        erlaubt, gesperrt = self.plan("geschichte", ["zahl", "ergebnis", "zahl", "pov"])
        self.assertEqual(gesperrt, ["ergebnis", "pov", "zahl"])
        self.assertEqual(erlaubt, ["beleg", "geheimnis", "frage", "liste", "warnung"])

    def test_sperren_und_menge_unveraendert(self):
        for letzte in (["beleg", "geheimnis", "ergebnis"], ["zahl", "zahl", "frage"], [], ["warnung", "liste", "pov"]):
            with self.subTest(letzte=letzte):
                soll, gesperrt = serie.mechanismus_plan("geschichte", [post(m) for m in letzte])
                erlaubt, ist = self.plan("geschichte", letzte)
                self.assertEqual((sorted(erlaubt), ist), (sorted(soll), gesperrt))

    def test_try_ai_behaelt_reihenfolge_bis_auf_quellen(self):
        soll, _ = serie.mechanismus_plan("ai-tricks", [post("pov")])
        self.assertEqual(self.plan("ai-tricks", ["pov"])[0], [m for m in soll if m not in ("liste", "beleg")] + ["beleg"])


class GleicheRegelFuerAlle(unittest.TestCase):
    """Autor, Chefredakteur und Kritiker sahen am 28.12. verschiedene Vorgaben für Zeile 1."""
    def setUp(self):
        self.enterContext(patch.object(team, "HOOK_PLAN", [["beleg", "geheimnis", "frage", "warnung"], ["zahl", "ergebnis"]]))
        self.enterContext(patch.object(team, "ROLLEN_LOG", [{"rolle": "Autor", "model": "writer"}]))
        self.prompts = {}

        def ruf(rolle, prompt, *a, **k):
            self.prompts.setdefault(rolle, []).append(prompt)
            team.ROLLEN_LOG.append({"rolle": rolle, "model": "judge"})
            if rolle in team.KRITIKER:
                return {} if k.get("mit_skills", True) else {"scores": [8]}
            return {"titel": "T", "zeilen": [("Wort " * 9).strip()] * 8, "varianten": []}
        self.enterContext(patch.object(team, "ruf", side_effect=ruf))

    def test_chef_kennt_erlaubte_und_gesperrte_typen(self):
        team.chefredakteur({"zeilen": ZEILEN}, {}, QUELLE, "geschichte", CFG)
        p = self.prompts["Chefredakteur"][0]
        for teil in ("- beleg:", "- geheimnis:", "- frage:", "BLOCKED", "zahl", "digit"):
            self.assertIn(teil, p)
        self.assertNotIn("- warnung:", p)

    def test_kritiker_kennen_sperren_ohne_bewertungsanweisung(self):
        _, urteile, note = team.kritiker_runde([{"zeilen": ZEILEN}], QUELLE, "geschichte", CFG)
        self.assertEqual((len(urteile), note), (4, 8))
        for name in team.KRITIKER:
            self.assertEqual(len(self.prompts[name]), 2)
            for p in self.prompts[name]:   # Lang- und Kurzform
                for teil in ("blocked by code right now: zahl, ergebnis", "keyword comment CTA", "1-10"):
                    self.assertIn(teil, p)
                for teil in ("points", "override", "may only"):   # Skala und Maßstab bleiben Nicos Entscheidung
                    self.assertNotIn(teil, p)

    def test_ohne_plan_kein_zusatz(self):
        with patch.object(team, "HOOK_PLAN", [None, []]):
            team.kritiker_runde([{"zeilen": ZEILEN}], QUELLE, "geschichte", CFG)
        self.assertNotIn("blocked by code", self.prompts["Hook-Kritiker"][0])

    def test_ziffernhinweis_nur_bei_gesperrter_zahl(self):
        self.assertNotIn("digit", serie.hook_anweisung(["frage"], "en", gesperrt=["pov"]))
        self.assertIn("digit", serie.hook_anweisung(["frage"], "en", gesperrt=["zahl"]))
        self.assertNotIn("BLOCKED", serie.hook_anweisung(["frage"]))


class Antwortfeld(unittest.TestCase):
    """Echte Fälle 22.-28.12.: {} von der Faktenprüfung, 'facts' statt 'fakten', 'zquotes' statt 'zitate'."""
    def setUp(self):
        self.enterContext(patch.object(team, "ROLLEN_LOG", []))
        self.enterContext(patch.object(auto, "LETZTES_MODELL", [None]))

    def llm(self, *antworten):
        rest = list(antworten)

        def antwort(prompt, **kw):
            auto.LETZTES_MODELL[0] = "modell"
            return json.dumps(rest.pop(0) if len(rest) > 1 else rest[0])
        return self.enterContext(patch.object(auto, "llm", side_effect=antwort))

    def test_leeres_objekt_ist_keine_zustimmung(self):
        llm = self.llm({}, {"probleme": [{"zeile": 1, "art": "falsch", "warum": "x"}]})
        self.assertFalse(team.faktenpruefer({"zeilen": ZEILEN}, QUELLE, "geschichte", CFG)[0])
        self.assertEqual(llm.call_count, 2)

    def test_nur_ungueltige_antworten_brechen_ab(self):
        for falsch in ({}, {"probleme": "keine"}, {"probleme": None}, {"ok": True}):
            with self.subTest(falsch=falsch):
                self.llm(falsch)
                with self.assertRaisesRegex(RuntimeError, "Faktenprüfung ohne gültige Antwort"):
                    team.faktenpruefer({"zeilen": ZEILEN}, QUELLE, "geschichte", CFG)

    def test_nur_ausdruecklich_ungenaue_stellen_bleiben_weich(self):
        for art, ok in (("ungenau", True), ("Ungenau ", True), ("falsch", False), ("false", False), ("invented", False),
                        ("", False), (None, False)):
            with self.subTest(art=art):
                self.llm({"probleme": [{"zeile": 1, "art": art, "warum": "x"}]})
                self.assertIs(team.faktenpruefer({"zeilen": ZEILEN}, QUELLE, "geschichte", CFG)[0], ok)
        self.llm({"probleme": []})
        self.assertEqual(team.faktenpruefer({"zeilen": ZEILEN}, QUELLE, "geschichte", CFG), (True, []))

    def test_falscher_feldname_fragt_naechste_route(self):
        llm = self.llm({"facts": ["a"]}, {"fakten": ["b"]})
        self.assertEqual(team.ruf("Rechercheur", "p", "geschichte", CFG, key="fakten", mit_skills=False), {"fakten": ["b"]})
        self.assertIn('"fakten"', llm.call_args.args[0])

    def test_bleibt_das_feld_aus_entscheidet_der_aufrufer(self):
        llm = self.llm({"facts": ["a"]})
        self.assertEqual(team.ruf("Rechercheur", "p", "geschichte", CFG, key="fakten", mit_skills=False), {"facts": ["a"]})
        self.assertLessEqual(llm.call_count, 4)

    def test_beleg_ohne_zitatfeld_einmal_nachfragen(self):
        llm = self.llm({"belegt": True, "zquotes": [SATZ]}, {"belegt": True, "zitate": [SATZ]})
        self.assertEqual(team.beleg_pruefer("k", TITEL, SATZ, "geschichte", CFG)["zitate"], [SATZ])
        self.assertEqual(llm.call_count, 2)
        llm = self.llm({"belegt": False, "zitate": []})
        team.beleg_pruefer("k", TITEL, SATZ, "geschichte", CFG)
        self.assertEqual(llm.call_count, 1)


class Endfassung(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(team, "QUELL_TITEL", TITEL))
        self.enterContext(patch.object(team, "HOOK_BELEG", {}))
        self.enterContext(patch.object(team, "HOOK_PLAN", [["frage", "beleg"], ["warnung", "zahl"]]))
        self.enterContext(patch.object(team, "TORE", []))
        self.geprueft = []
        self.fakten = [(True, [])]

        def fakten(d, *a):
            self.geprueft.append(tuple(d["zeilen"]))
            return self.fakten.pop(0) if len(self.fakten) > 1 else self.fakten[0]
        self.fp = self.enterContext(patch.object(team, "faktenpruefer", side_effect=fakten))
        self.ruf = self.enterContext(patch.object(team, "ruf", side_effect=self.antwort))
        self.hook_neu = "Why did ghosts burn the town?"
        self.neu = {"2": "The mayor kept a diary about the fire."}

    def antwort(self, rolle, prompt, *a, **k):
        if rolle == "Beleg-Pruefer":
            return {"belegt": False, "zitate": []}
        return {"zeile": self.hook_neu} if k["key"] == "zeile" else {"neu": self.neu}

    def binden(self, hook, ersatz=()):
        return team.finaler_einstieg({"zeilen": [hook, *ZEILEN[1:]]}, QUELLE, "geschichte", CFG, ersatz=ersatz)

    def test_vorhandene_belegte_zeile_rettet_den_termin(self):
        d = self.binden("Why did ghosts sink the fleet?", ["Never trust a harbour.", ZEILEN[0]])
        self.assertEqual((d["zeilen"][0], d["mechanismus"]), (ZEILEN[0], "frage"))
        self.assertEqual(self.geprueft[-1], tuple(d["zeilen"]))
        self.assertEqual(d["_belegt"], tuple(d["zeilen"]))

    def test_ersatz_braucht_alle_pruefungen(self):
        lang = "Why did " + "very " * 9 + "many wooden ships burn at the harbour?"
        for ersatz, fakten in (((), True), (["Never trust a harbour."], True), (["In 1889 forty wooden ships burn."], True),
                               ([lang], True), (["Why did dragons eat the moon?"], True), ([ZEILEN[0]], False)):
            with self.subTest(ersatz=ersatz):
                self.fakten = [(fakten, [] if fakten else [{"zeile": 0, "art": "falsch"}])]
                with self.assertRaises(kritiker_check.HarteSperre):
                    self.binden("Why did ghosts sink the fleet?", ersatz)

    def test_ersatz_ist_begrenzt(self):
        self.fakten = [(False, [{"zeile": 0, "art": "falsch"}])]
        ersatz = [f"Why did forty wooden ships burn at the harbour {w}?" for w in ("tonight", "again", "twice", "first", "last")]
        with self.assertRaises(kritiker_check.HarteSperre):
            self.binden("Why did ghosts sink the fleet?", ersatz)
        self.assertLessEqual(len(self.geprueft), 3)

    def test_andere_zeile_wird_einmal_repariert(self):
        # Fall Waratah 28.12. 14:07: nicht der neue Einstieg, sondern Zeile 4 war unbelegt.
        self.hook_neu = ZEILEN[0]
        self.fakten = [(False, [{"zeile": 2, "art": "falsch"}]), (True, [])]
        d = self.binden("Why did ghosts sink the fleet?")
        self.assertEqual((d["zeilen"][0], d["zeilen"][2]), (ZEILEN[0], self.neu["2"]))
        self.assertEqual(d["_belegt"], tuple(d["zeilen"]))
        self.fakten = [(False, [{"zeile": 2, "art": "falsch"}])]
        self.geprueft.clear()
        with self.assertRaisesRegex(kritiker_check.HarteSperre, "Endfassung scheitert an Faktenprüfung"):
            self.binden("Why did ghosts sink the fleet?", [ZEILEN[0]])
        self.assertEqual(len(self.geprueft), 2)

    def test_unveraenderter_belegter_einstieg_ohne_neue_faktenpruefung(self):
        d = self.binden(ZEILEN[0], ["Was the diary real?"])
        self.assertEqual(d["zeilen"], ZEILEN)
        self.fp.assert_not_called()


class Fruehsperre(unittest.TestCase):
    def test_grund_steht_vor_jeder_bildarbeit_fest(self):
        cfg = dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True)
        for note, grund in ((None, "skript_note_fehlt"), (7.99, "skript_note_unter_8"), (float("nan"), "skript_note_fehlt")):
            with self.subTest(note=note), self.assertRaisesRegex(RuntimeError, grund):
                stimmen.freigabe(cfg, note)
        with self.assertRaisesRegex(RuntimeError, "stimmprofil_fehlt"):
            stimmen.freigabe(dict(cfg, elevenlabs={}), 9)
        stimmen.freigabe(cfg, 8)
        stimmen.freigabe(dict(cfg, nur_elevenlabs=False), None)   # Ausweichstimme erlaubt: Entscheidung bleibt in stimme()

    def test_themenplanung_nennt_bildbedarf(self):
        prompts = []
        with patch.object(gehirn, "THEMEN", Path("themen-probe.json")), patch.object(gehirn, "system_prompt", return_value=""):
            for cfg in (auto.NICHEN["geschichte"], auto.NICHEN["ai-tricks"]):
                gehirn.naechstes_thema("probe", cfg, lambda p, **k: prompts.append(p) or '["A b: c d"]')
        self.assertIn("Wikimedia Commons", prompts[0])
        self.assertNotIn("Wikimedia Commons", prompts[1])


class Diagnosegrund(unittest.TestCase):
    def test_sammelgrund_nennt_die_protokollierte_ursache(self):
        import diagnose_2812 as diagnose
        sperre = "gesperrt (Stimmprofil oder finale Tonabnahme fehlt oder weicht ab)"
        for extra, soll in (({"ausweichstimme": "skript_note_unter_8"}, "Skriptnote unter 8"), ({}, "Stimmprofil oder Tonabnahme"),
                            ({"ausweichstimme": "tageslimit"}, "Stimmprofil oder Tonabnahme")):
            self.assertEqual(diagnose.grund({"ereignis": "video", "post": sperre, **extra}), soll)
        for note, soll in ((None, "Skriptnote fehlt"), (7.99, "Skriptnote unter 8")):   # Meldungen seit 28.12.
            try:
                stimmen.freigabe(dict(auto.NICHEN["geschichte"], noten_sperre_aktiv=True), note)
            except RuntimeError as e:
                self.assertEqual(diagnose.grund({"ereignis": "fehler", "fehler": str(e)}), soll)
