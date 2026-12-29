"""Freie Vorprüfung von Artikel und Bildbestand vor jedem Modellaufruf. Wikimedia ist eine Attrappe."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

assert getattr(sys, "offline_guard", False)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gf"))
import auto, gehirn, medien, team

CFG = dict(auto.NICHEN["geschichte"], _nische="geschichte")


def artikel(name, jahr=1889):
    return (name, f"The {name} was a large blaze that destroyed the old harbour quarter of the town in {jahr}. " * 12, "https://x.invalid")


def bilder(n, jahr):
    return [dict(url=f"u{jahr}{i}", titel=f"File:{jahr} {i}.jpg", beschreibung="", jahr=jahr) for i in range(n)]


class Vorpruefung(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.artikel, self.bilder, self.offen = {}, {}, []
        self.enterContext(patch.object(gehirn, "THEMEN", tmp / "themen.json"))
        self.enterContext(patch.object(auto, "STATE", tmp / "state.json"))
        self.enterContext(patch.multiple(team, BISHER=[], FAMILIEN_GESPERRT=set(), VORPRUEFUNG={}, ARTIKELTITEL={}, VORPRUEF_ZEIT=[0.0]))
        self.wiki = self.enterContext(patch.object(medien, "wikipedia", side_effect=lambda s: self.artikel.get(s)))
        self.enterContext(patch.object(medien, "artikel_bilder", side_effect=lambda t: self.bilder.get(t, [])))
        self.enterContext(patch.object(medien, "commons", return_value=[]))
        self.llm = self.enterContext(patch.object(auto, "llm", side_effect=AssertionError("kein Modellaufruf erwartet")))
        self.ruf = self.enterContext(patch.object(team, "ruf", side_effect=lambda rolle, prompt, *a, **k: self.prompt(prompt)))
        self.prompts = []

    def prompt(self, text):
        self.prompts.append(text)
        return {"wahl": 0}

    def thema(self, name, hook="It burned.", *, art=True, n=9, jahr=1889, bildjahr=None):
        if art:
            self.artikel[name] = artikel(name, jahr)
            self.bilder[name] = bilder(n, bildjahr or jahr)
        self.offen.append(f"{name}: {hook}")
        return self.offen[-1]

    def waehlen(self):
        gehirn.THEMEN.write_text(json.dumps({"geschichte": {"offen": self.offen, "erledigt": []}}), encoding="utf-8")
        wahl = team.themen_wahl("geschichte", CFG)
        return wahl, json.loads(gehirn.THEMEN.read_text(encoding="utf-8"))["geschichte"]

    def test_unbrauchbare_themen_ohne_modellaufruf_weg(self):
        ohne = self.thema("Yellow Quay", art=False)
        wenig = self.thema("Red Mill fire", n=7)
        falsche_zeit = self.thema("Blue Mill fire", jahr=1978, bildjahr=1909)
        gut = self.thema("Harbour fire")
        self.offen += ["Reserve a: x", "Reserve b: y", "Reserve c: z"]
        wahl, b = self.waehlen()
        self.assertEqual(wahl, gut)
        self.assertTrue({ohne, wenig, falsche_zeit} <= set(b["erledigt"]))
        self.ruf.assert_not_called()   # nur ein Kandidat übrig, nichts zu wählen

    def test_nicht_gewaehlte_bleiben_im_vorrat_und_werden_nicht_neu_abgefragt(self):
        a, b_, c = (self.thema(f"{n} fire") for n in ("Harbour", "Station", "Theatre"))
        self.offen += ["Reserve a: x", "Reserve b: y", "Reserve c: z"]
        wahl, vorrat = self.waehlen()
        self.assertEqual((wahl, self.ruf.call_count), (a, 1))
        self.assertTrue({b_, c} <= set(vorrat["offen"]))
        n = self.wiki.call_count
        self.assertEqual(team.vorpruefen(b_, CFG)[0], b_)
        self.assertEqual(self.wiki.call_count, n)

    def test_richtiger_artikel_mit_erfundenem_zusatz_wird_gerettet(self):
        # 29.12.: "The Axeman of New Orleans" gegen den Artikel "Axeman of New Orleans" verworfen.
        roh = "The Harbour fire: Six iron doors smashed by a heavy chisel while bells rang."
        self.artikel["The Harbour fire"] = artikel("Harbour fire")
        self.bilder["Harbour fire"] = bilder(9, 1889)
        self.assertFalse(team._passt(roh, self.artikel["The Harbour fire"]))
        neu, grund, _ = team.vorpruefen(roh, CFG)
        self.assertTrue(neu.startswith("The Harbour fire: The Harbour fire was a large blaze"), (neu, grund))
        self.assertTrue(team._passt(neu, self.artikel["The Harbour fire"]))

    def test_fremder_artikel_wird_nicht_untergeschoben(self):
        self.artikel["Harbour ghost"] = artikel("Harbour fire")
        self.bilder["Harbour fire"] = bilder(9, 1889)
        self.assertIsNone(team.vorpruefen("Harbour ghost: Six iron doors smashed by a chisel.", CFG)[0])

    def test_ausfall_von_wikimedia_verwirft_nichts(self):
        t = self.thema("Harbour fire")

        def aus(*a):
            medien.AUSFAELLE[0] += 1
        for name, leer in (("wikipedia", None), ("artikel_bilder", []), ("commons", [])):
            with self.subTest(name=name), patch.object(team, "VORPRUEFUNG", {}), \
                    patch.object(medien, name, side_effect=lambda *a, leer=leer: aus() or leer):
                if name == "commons":
                    self.bilder["Harbour fire"] = []
                neu, _, sicher = team.vorpruefen(t, CFG)
                self.assertEqual((neu, sicher), (t, False))
                self.assertEqual(team.VORPRUEFUNG, {})   # nicht geprüft ist kein Ergebnis

    def ausfall(self, *namen):
        """Commons-Suche überlastet, für diese Artikel bleibt der Bestand dadurch zu klein."""
        for n in namen:
            self.bilder[n] = []

        def commons(titel, n=12):
            medien.AUSFAELLE[0] += 1
            return []
        self.enterContext(patch.object(medien, "commons", side_effect=commons))
        self.enterContext(patch.object(medien, "commons_kategorie", return_value=[]))

    def test_genug_artikelbilder_zaehlen_trotz_teilausfall(self):
        t = self.thema("Harbour fire")
        self.ausfall()
        self.assertEqual(team.vorpruefen(t, CFG)[::2], (t, True))

    def test_belegtes_thema_vor_unsicheren_die_im_vorrat_bleiben(self):
        unsicher = [self.thema(f"Quay {i} fire") for i in range(3)]
        gut = self.thema("Harbour fire")
        self.offen += ["Reserve a: x", "Reserve b: y", "Reserve c: z"]
        self.ausfall("Quay 0 fire", "Quay 1 fire", "Quay 2 fire")
        wahl, b = self.waehlen()
        self.assertEqual(wahl, gut)
        self.assertTrue(set(unsicher) <= set(b["offen"]))
        self.assertFalse(set(unsicher) & set(b["erledigt"]))

    def test_vollausfall_verhaelt_sich_wie_frueher(self):
        alle = [self.thema(f"Quay {i} fire") for i in range(9)]

        def aus(*a):
            medien.AUSFAELLE[0] += 1
        with patch.object(medien, "wikipedia", side_effect=aus):
            wahl, b = self.waehlen()
        self.assertEqual((wahl, self.ruf.call_count), (alle[0], 1))
        self.assertEqual(len(b["offen"]), 8)
        self.assertEqual(b["erledigt"], [wahl])

    def test_gesperrte_familie_belegt_vor_unsicher(self):
        unsicher = self.thema("Old Pier murders", "Two victims murdered.")
        gut = self.thema("Harbour murders", "Two victims murdered.")
        spaeter = [self.thema(f"Quay {i} murders", "Two victims murdered.") for i in range(3)]
        self.ausfall("Old Pier murders")
        self.llm.side_effect = RuntimeError("LLM nicht erreichbar")
        with patch.object(team, "FAMILIEN_GESPERRT", {"verbrechen"}):
            wahl, b = self.waehlen()
        self.assertEqual(wahl, gut)
        self.assertEqual(set(b["offen"]), {unsicher, *spaeter})
        self.assertEqual(b["erledigt"], [gut])

    def test_schon_benutzte_quelle(self):
        t = self.thema("Harbour fire")
        auto.STATE.write_text(json.dumps({"geschichte_quellen": ["Harbour fire"]}))
        self.assertIsNone(team.vorpruefen(t, CFG)[0])

    def test_jahr_nur_verwerfen_wenn_kein_jahr_des_artikels_passt(self):
        t = self.thema("Harbour fire", jahr=1978, bildjahr=1889)
        self.assertIsNone(team.vorpruefen(t, CFG)[0])
        self.artikel["Harbour fire"] = (t[:12], self.artikel["Harbour fire"][1] + " An earlier fire broke out in 1889.", "u")
        with patch.object(team, "VORPRUEFUNG", {}):
            self.assertEqual(team.vorpruefen(t, CFG)[0], t)

    def test_gesperrte_familie_wird_vor_der_ausnahme_geprueft(self):
        schlecht = self.thema("Old Pier murders", "Two victims murdered.", art=False)
        gut = self.thema("Harbour murders", "Two victims murdered.")
        self.offen += ["Reserve a: x", "Reserve b: y", "Reserve c: z"]
        with patch.object(team, "FAMILIEN_GESPERRT", {"verbrechen"}):
            wahl, b = self.waehlen()
        self.assertEqual(wahl, gut)
        self.assertNotIn(schlecht, b["offen"])
        self.assertIn(schlecht, b["erledigt"])

    def test_leerer_vorrat_nimmt_die_archivreserve(self):
        for i in range(8):
            self.thema(f"Quay {i} fire", art=False)
        self.llm.side_effect = RuntimeError("LLM nicht erreichbar")
        with patch.object(team, "archivreserve", return_value="Johnstown Flood: x") as reserve:
            self.assertEqual(self.waehlen()[0], "Johnstown Flood: x")
            reserve.assert_called_once()

    def test_bekannter_titel_spart_den_ersten_rechercheaufruf(self):
        t = self.thema("Harbour fire")
        team.vorpruefen(t, CFG)
        with self.assertRaisesRegex(RuntimeError, "keine belastbare Quelle"):
            team.recherche(t, "geschichte", CFG)
        self.assertFalse([p for p in self.prompts if "exact English Wikipedia article title" in p])

    def test_zeitgrenze_beendet_die_netzabfragen(self):
        # Dauerhaftes 429: jede Abfrage schläft rund 95 s.
        uhr = [0.0]

        def langsam(s):
            uhr[0] += 95
            medien.AUSFAELLE[0] += 1
        for i in range(12):
            self.thema(f"Quay {i} fire")
        with patch.object(medien, "wikipedia", side_effect=langsam) as wiki, patch.object(team.time, "monotonic", side_effect=lambda: uhr[0]):
            for _ in range(3):   # mehrere Themenwahlen in einem Bau
                self.assertTrue(self.waehlen()[0])
        self.assertLessEqual(wiki.call_count, 3)

    def test_rettungssatz_darf_die_familiensperre_nicht_umgehen(self):
        roh = self.thema("Harbour fire", "Six iron doors rattled in the wind.")
        gut = self.thema("Station fire")
        self.offen += ["Reserve a: x", "Reserve b: y", "Reserve c: z"]
        self.artikel["Harbour fire"] = ("Harbour fire", "The Harbour fire began after three murders, a robbery and the killing of two victims in 1889. " * 14, "u")
        with patch.object(team, "FAMILIEN_GESPERRT", {"verbrechen"}):
            self.assertNotIn(team.serie.familie(roh), {"verbrechen"})
            wahl, b = self.waehlen()
        self.assertEqual(wahl, gut)
        self.assertIn(roh, b["offen"])

    def test_hoechstens_eine_themenplanung_je_wahl(self):
        for i in range(4):
            self.thema(f"Quay {i} fire", art=False)
        for antwort in (RuntimeError("LLM nicht erreichbar"), json.dumps([f"Pier {i} fire: x" for i in range(4)])):
            with self.subTest(antwort=str(antwort)[:20]), patch.object(gehirn, "system_prompt", return_value=""), \
                    patch.object(team, "archivreserve", return_value=None):
                self.llm.reset_mock()
                self.llm.side_effect = [antwort] * 9
                self.assertIsNone(self.waehlen()[0])
                self.assertEqual(self.llm.call_count, 1)

    def test_andere_kanaele_unberuehrt(self):
        self.assertEqual(team.vorpruefen("Ein Trick", auto.NICHEN["ai-tricks"])[0], "Ein Trick")
        self.wiki.assert_not_called()


class Fehlerzaehler(unittest.TestCase):
    def test_verdeckter_fehler_der_titelsuche_und_fehlerobjekte(self):
        def get(url):
            if "opensearch" in url:
                raise OSError("429")
            return {"query": {"search": []}}
        with patch.object(medien, "_get", side_effect=get):
            n = medien.AUSFAELLE[0]
            self.assertIsNone(medien.wikipedia("x"))
            self.assertGreater(medien.AUSFAELLE[0], n)
        with patch.object(medien, "_get", return_value={"error": {"code": "ratelimited"}}):
            for f in (medien.artikel_bilder, medien.commons_kategorie):
                n = medien.AUSFAELLE[0]
                self.assertEqual(f("x"), [])
                self.assertGreater(medien.AUSFAELLE[0], n, f.__name__)

    def test_netzfehler_ist_kein_leeres_ergebnis(self):
        with patch.object(medien, "_get", side_effect=OSError("aus")), patch.object(medien, "_COMMONS_PAUSE_BIS", 0.0):
            for f in (medien.wikipedia, medien.artikel_bilder, medien.commons, medien.commons_kategorie):
                n = medien.AUSFAELLE[0]
                self.assertFalse(f("x"))
                self.assertGreater(medien.AUSFAELLE[0], n, f.__name__)
        with patch.object(medien, "_get", return_value={"error": {"code": "cirrussearch-too-busy-error"}}), \
                patch.object(medien, "_COMMONS_PAUSE_BIS", 0.0):
            n = medien.AUSFAELLE[0]
            medien.commons("x")
            medien.commons("x")   # Pause nach Überlast ist ebenfalls kein Befund
            self.assertEqual(medien.AUSFAELLE[0], n + 2)
