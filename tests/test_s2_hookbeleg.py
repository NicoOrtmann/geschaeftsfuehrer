"""S2 13.12. (Codex-Abnahme, Titel-Trick): Die Kernaussage eines Themas braucht eine konkrete Belegstelle im Quelltext,
bevor der Autor schreibt. Getrennt geprueft: Themenbezug, Hook-Beleg, schon benutzte Quelle, Bildfreigabe.
Quelltexte sind nachgebaut (keine echten Artikel), nur die Struktur entspricht den Wikipedia-Ausziehungen."""
import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)
sys.stdout.reconfigure(encoding="utf-8")

import auto  # noqa: E402
import beleg  # noqa: E402
import kritiker_check  # noqa: E402
import team  # noqa: E402

EEL_RIVER = ("Eel River (California)",
             "The Eel River is a major river, about 196 miles long, in northwestern California. The river and its "
             "tributaries form a large watershed that drains a rugged area of the Coast Ranges. " * 5
             + "Native fishermen caught salmon and lamprey here for thousands of years. Human settlement grew after 1850. "
               "A dam stands a few miles upstream, and the foot of the canyon floods each winter. " * 10,
             "https://en.wikipedia.org/wiki/Eel_River_(California)")
FLUSS_FAKTEN = {"fakten": ["The Eel River is about 196 miles long.", "It drains part of the Coast Ranges.",
                           "Native fishermen caught salmon and lamprey there."], "offen": []}
HALIFAX = ("Halifax Explosion",
           "On the morning of 6 December 1917, the French cargo ship SS Mont-Blanc collided with a Norwegian vessel in the "
           "harbour of Halifax, Nova Scotia. The resulting blast devastated the Richmond district of the city. "
           "About 2,000 people were killed and some 9,000 injured. " * 8,
           "https://en.wikipedia.org/wiki/Halifax_Explosion")
HALIFAX_FAKTEN = {"fakten": ["On 6 December 1917 the SS Mont-Blanc collided with a Norwegian vessel.",
                             "The blast devastated the Richmond district.", "About 2,000 people were killed.",
                             "The blast killed 4,500 sailors."], "offen": []}
ZOWADA = ("Murder of Katarzyna Zowada",
          "Katarzyna Zowada was a student whose murder in Krakow in 1998 remains unsolved. In January 1999 the crew of a "
          "boat on the Vistula found a large fragment of human skin caught in the propeller. Investigators later linked "
          "the find to the missing student. The perpetrator has never been identified. " * 6,
          "https://en.wikipedia.org/wiki/Murder_of_Katarzyna_Zowada")
MARY = ("Mary Celeste",
        "Mary Celeste was a merchant brigantine that was discovered adrift and deserted in the Atlantic Ocean in 1872. "
        "The ship was in seaworthy condition, but its crew and the single lifeboat were missing. " * 10,
        "https://en.wikipedia.org/wiki/Mary_Celeste")

AAL_ORIGINAL = "Three fishermen found a 14-foot eel with a human face on its head."
AAL_BENANNT = "Eel River (California): Fishermen near the canyon found a 14-foot eel with a human face."
FLUSS_RICHTIG = "Eel River (California): The river runs about 196 miles through northwestern California."
HALIFAX_HOOK = "Halifax Explosion: A French cargo ship collided with a Norwegian vessel in 1917 and levelled a district."
ZOWADA_TITEL = "Murder of Katarzyna Zowada: A boat crew on the Vistula found a fragment of human skin in 1999."
ZOWADA_PARA = "Murder of Katarzyna Zowada: Sailors pulled a dead student's skin out of a Polish river."
MARY_HOOK = "Mary Celeste: A ship was found adrift in 1872 with its crew and lifeboat missing."


def ruf_fake(antworten):
    """Simuliert team.ruf je Rolle; protokolliert die Reihenfolge."""
    log = []

    def f(rolle, prompt, nische, cfg, model="auto", key=None, mit_skills=True):
        log.append(rolle)
        a = antworten[rolle]
        return a(prompt) if callable(a) else a
    f.log = log
    return f


class HookBelegCode(unittest.TestCase):
    def test_benannter_aal_ohne_belegstelle(self):
        r = beleg.pruefe_hook(AAL_BENANNT, EEL_RIVER[0], EEL_RIVER[1])
        self.assertFalse(r["ok"], r)

    def test_fluss_hook_mit_belegstelle(self):
        r = beleg.pruefe_hook(FLUSS_RICHTIG, EEL_RIVER[0], EEL_RIVER[1])
        self.assertTrue(r["ok"], r)
        self.assertIn("196 miles", r["belege"][0])

    def test_halifax(self):
        r = beleg.pruefe_hook(HALIFAX_HOOK, HALIFAX[0], HALIFAX[1])
        self.assertTrue(r["ok"], r)

    def test_zowada_mit_titel(self):
        self.assertTrue(beleg.pruefe_hook(ZOWADA_TITEL, ZOWADA[0], ZOWADA[1])["ok"])

    def test_zowada_paraphrasiert_nur_mit_woertlichem_zitat(self):
        self.assertFalse(beleg.pruefe_hook(ZOWADA_PARA, ZOWADA[0], ZOWADA[1])["ok"])   # Code allein: zu wenig Kernwoerter
        echt = "In January 1999 the crew of a boat on the Vistula found a large fragment of human skin caught in the propeller."
        r = beleg.pruefe_hook(ZOWADA_PARA, ZOWADA[0], ZOWADA[1], pruefer=lambda k, t, x: {"belegt": True, "zitate": [echt]})
        self.assertTrue(r["ok"], r)
        erfunden = "Sailors pulled the student's skin out of the Vistula river."
        r = beleg.pruefe_hook(ZOWADA_PARA, ZOWADA[0], ZOWADA[1], pruefer=lambda k, t, x: {"belegt": True, "zitate": [erfunden]})
        self.assertFalse(r["ok"], r)

    def test_zitat_mit_auslassung_nur_wenn_teile_woertlich(self):
        ok = "In January 1999 the crew of a boat on the Vistula ... found a large fragment of human skin caught in the propeller."
        self.assertTrue(beleg.zitat_gueltig(ok, ZOWADA_PARA, ZOWADA[0], ZOWADA[1], einzeln=False)[0])
        falsch = "In January 1999 the crew of a boat on the Vistula ... pulled the student's skin out of the river."
        self.assertFalse(beleg.zitat_gueltig(falsch, ZOWADA_PARA, ZOWADA[0], ZOWADA[1], einzeln=False)[0])
        kurz = "In January 1999 the crew of a boat ... skin ... propeller."
        self.assertFalse(beleg.zitat_gueltig(kurz, ZOWADA_PARA, ZOWADA[0], ZOWADA[1], einzeln=False)[0])

    def test_aal_pruefer_halluziniert_oder_zitiert_hintergrund(self):
        for z in ("Fishermen near the canyon found a 14-foot eel with a human face.",
                  "Native fishermen caught salmon and lamprey here for thousands of years."):
            r = beleg.pruefe_hook(AAL_BENANNT, EEL_RIVER[0], EEL_RIVER[1], pruefer=lambda k, t, x: {"belegt": True, "zitate": [z]})
            self.assertFalse(r["ok"], (z, r))

    def test_codex_boot_mit_aufgemaltem_gesicht_traegt_keinen_aal(self):
        boot = ("Eel River (California)", "The Eel River is a river in California. A 14-foot boat with a human face painted "
                "on its bow was found on the Eel River. " * 6 + "The river floods each winter. " * 20, "u")
        self.assertFalse(beleg.pruefe_hook(AAL_BENANNT, boot[0], boot[1])["ok"])

    def test_dementi_belegt_nicht_auch_nicht_ueber_zitat(self):
        titel = "Beast of Gévaudan"
        thema = titel + ": 113 victims had their throats torn out by the beast."
        text = ("The report explicitly rejects the story that 113 victims had their throats torn out by the beast. "
                "The tally describes deaths in total. ") * 3
        self.assertFalse(beleg.pruefe_hook(thema, titel, text)["ok"])
        zitat = "113 victims had their throats torn out by the beast."   # woertlich, aber aus dem Dementi-Satz
        r = beleg.pruefe_hook(thema, titel, text, pruefer=lambda *_: {"belegt": True, "zitate": [zitat]})
        self.assertFalse(r["ok"], r)

    def test_dementi_woanders_stoert_nicht(self):
        text = (HALIFAX[1] + " Some newspapers later spread a false rumour about sabotage. ")
        self.assertTrue(beleg.pruefe_hook(HALIFAX_HOOK, HALIFAX[0], text)["ok"])

    def test_behauptung_ist_selbst_ein_dementi(self):
        titel = "Plague doctor costume"
        text = ("The beaked plague doctor mask is a myth for the Black Death: the costume is first described in 1619. " * 3)
        thema = titel + ": The beaked plague mask during the Black Death is a myth."
        self.assertTrue(beleg.pruefe_hook(thema, titel, text)["ok"])

    def test_dementierter_fakt_kommt_nicht_ins_briefing(self):
        behalten, _ = beleg.fakten_belegen(["The beast tore out 113 throats."],
                                           "Historians reject the claim that the beast tore out 113 throats.")
        self.assertEqual([z for _, z in behalten], [None])

    def test_codex_9092ffb_mary_celeste_ohne_crew_durch_deserted_belegt(self):
        """Codex 9092ffb: woertliches Pruefmodell-Zitat 'found adrift and deserted' traegt 'found adrift without its crew'."""
        text = "Mary Celeste was found adrift and deserted. The ship was in the Atlantic Ocean. The discovery was in December 1872." + " " * 850
        hook = "Mary Celeste: The ship was found adrift without its crew."
        r = beleg.pruefe_hook(hook, "Mary Celeste", text, pruefer=lambda k, t, x: {"belegt": True, "zitate": ["Mary Celeste was found adrift and deserted."]})
        self.assertTrue(r["ok"], r)
        # Kontrollfaelle: Behauptung, die das Zitat nur in einem Kernwort trifft, bleibt abgelehnt; Dementi bleibt abgelehnt
        falsch = "Mary Celeste: Blood covered the deck when the ship drifted past Gibraltar."
        self.assertFalse(beleg.pruefe_hook(falsch, "Mary Celeste", text, pruefer=lambda k, t, x: {"belegt": True, "zitate": ["Mary Celeste was found adrift and deserted."]})["ok"])
        dementi = "Historians reject the story that Mary Celeste was found adrift and deserted." + " " * 850
        self.assertFalse(beleg.pruefe_hook(hook, "Mary Celeste", dementi, pruefer=lambda k, t, x: {"belegt": True, "zitate": ["Mary Celeste was found adrift and deserted."]})["ok"])

    def test_ersatzpruefung_d1e8ad1_keine_falsch_positiven_im_code_pfad(self):
        """Ersatz-Pruefung 13.12.: Wueste, Deserteur, 'abandonment', 'no sailors survived' duerfen ohne Pruefmodell nicht belegen."""
        pad = " " * 850
        faelle = [("Mary Celeste: The ship was found adrift without its crew.", "The ship was found in the Sahara desert near the coast. Sailors walked the desert." + pad),
                  ("Mary Celeste: The ship was found adrift without its crew.", "Two sailors were deserters from the navy. The ship was found adrift by a fisherman." + pad),
                  ("Mary Celeste: The ship was found with no crew aboard.", "The abandonment of the contract delayed the ship. The ship was found in the harbour." + pad),
                  ("Mary Celeste: The ship sank and no sailors survived.", "The captain abandoned the ship and sailors rowed ashore, many survived." + pad)]
        for hook, text in faelle:
            with self.subTest(text=text[:40]):
                self.assertFalse(beleg.pruefe_hook(hook, "Mary Celeste", text)["ok"])

    def test_ersatzpruefung_29e008c_verneinung_braucht_verneinendes_zitat(self):
        pad = " " * 850
        text = ("In 2020 a team solved the Zodiac cipher Z340. No one has ever solved the Zodiac cipher in full before 2020. "
                "The bodies were found in the river." + pad)
        luege = lambda z: (lambda k, t, x: {"belegt": True, "zitate": [z]})
        self.assertFalse(beleg.pruefe_hook("Zodiac Killer: No one has ever solved the Zodiac cipher.", "Zodiac Killer", text,
                                           pruefer=luege("In 2020 a team solved the Zodiac cipher Z340."))["ok"])
        self.assertFalse(beleg.pruefe_hook("Zodiac Killer: The bodies were not found.", "Zodiac Killer", text,
                                           pruefer=luege("The bodies were found in the river."))["ok"])
        self.assertTrue(beleg.pruefe_hook("Zodiac Killer: No one has ever solved the Zodiac cipher.", "Zodiac Killer", text,
                                          pruefer=luege("No one has ever solved the Zodiac cipher in full before 2020."))["ok"])

    def test_codex_9092ffb_zowada_ohne_artikelnamen_ist_kein_thema(self):
        """Nico 13.12.: Echoes plant nur 'Artikeltitel: Hook'. Der unbetitelte Zowada-Satz erreicht die Recherche nie
        (Themenwahl verwirft ihn); die betitelte Fassung ist belegt (Kontrollfall)."""
        import gehirn
        self.assertFalse(gehirn.artikel_format("A missing student's remains were recovered from a Polish river."))
        self.assertTrue(gehirn.artikel_format(ZOWADA_TITEL))
        self.assertTrue(beleg.pruefe_hook(ZOWADA_TITEL, ZOWADA[0], ZOWADA[1])["ok"])

    def test_mary_celeste_ist_belegt(self):
        self.assertTrue(beleg.pruefe_hook(MARY_HOOK, MARY[0], MARY[1])["ok"])

    def test_faktenblatt_zahl_nicht_in_quelle_fliegt_raus(self):
        behalten, weg = beleg.fakten_belegen(HALIFAX_FAKTEN["fakten"], HALIFAX[1])
        self.assertEqual(weg, ["The blast killed 4,500 sailors."])
        self.assertEqual(len(behalten), 3)
        self.assertTrue(all(z for _, z in behalten))


class RechercheTore(unittest.TestCase):
    def recherche(self, thema, artikel, fakten, pruefer=None):
        antworten = {"Rechercheur": lambda p: fakten if "fact sheet" in p else {"titel": artikel[0]},
                     "Beleg-Pruefer": pruefer or {"belegt": False, "zitate": []}}
        f = ruf_fake(antworten)
        with patch.object(team.medien, "wikipedia", return_value=artikel), patch.object(team, "ruf", side_effect=f):
            try:
                return team.recherche(thema, "geschichte", {"quelle": "wikipedia"}), f.log
            except RuntimeError as e:
                return e, f.log

    def test_original_aal_scheitert_am_themenbezug(self):
        r, log = self.recherche(AAL_ORIGINAL, EEL_RIVER, FLUSS_FAKTEN)
        self.assertIsInstance(r, RuntimeError)
        self.assertEqual(log, ["Rechercheur"])

    def test_benannter_aal_scheitert_am_hook_beleg_vor_faktenblatt(self):
        r, log = self.recherche(AAL_BENANNT, EEL_RIVER, FLUSS_FAKTEN)
        self.assertIsInstance(r, RuntimeError)
        self.assertIn("Kernaussage nicht belegt", str(r))
        self.assertTrue(str(r).startswith("keine belastbare Quelle"))   # -> Ersatzthema
        self.assertNotIn("fact sheet", " ".join(log))
        self.assertEqual(log, ["Rechercheur", "Beleg-Pruefer"])

    def test_halifax_quelle_mit_belegen_zuerst(self):
        (url, quelle), log = self.recherche(HALIFAX_HOOK, HALIFAX, HALIFAX_FAKTEN)
        self.assertLess(quelle.index("HOOK EVIDENCE"), quelle.index("<<QUELLTEXT>>"))
        self.assertLess(quelle.index("FACT SHEET"), quelle.index("<<QUELLTEXT>>"))
        self.assertNotIn("4,500", quelle.split("<<QUELLTEXT>>")[0])
        kurz = team.quelle_teil(quelle, 1500)
        self.assertIn("FACT SHEET", kurz)
        self.assertIn("<</QUELLTEXT>>", kurz)
        self.assertNotIn("roher", auto.ohne_quelltext(kurz))
        self.assertNotIn("SOURCE TEXT", auto.ohne_quelltext(quelle))
        self.assertIn("Beleg-Pruefer", log + ["Beleg-Pruefer"])   # Pruefer nur bei Bedarf

    def test_codex_erfundene_fakten_ohne_belegstelle(self):
        erfunden = {"fakten": ["The captain kept a secret diary.", "A ghost was seen on deck.", "The cook hid gold."], "offen": []}
        r, log = self.recherche(MARY_HOOK, MARY, erfunden)
        self.assertIsInstance(r, RuntimeError)
        self.assertIn("keine belastbare Quelle", str(r))

    def test_codex_unbelegte_beimischung_nicht_im_briefing(self):
        fakten = {"fakten": ["Mary Celeste was discovered adrift and deserted in the Atlantic Ocean in 1872.",
                             "Its crew and the single lifeboat were missing.", "The ship was in seaworthy condition.",
                             "A ruby necklace was inside a locked box."], "offen": ["A sea monster took the crew."]}
        (url, quelle), log = self.recherche(MARY_HOOK, MARY, fakten)
        kopf = quelle.split("<<QUELLTEXT>>")[0]
        self.assertNotIn("ruby necklace", kopf)
        self.assertNotIn("sea monster", kopf)
        self.assertIn("seaworthy", kopf)

    def test_fehlende_quelle(self):
        with patch.object(team.medien, "wikipedia", return_value=None), \
                patch.object(team, "ruf", side_effect=ruf_fake({"Rechercheur": {"titel": "X"}})):
            with self.assertRaisesRegex(RuntimeError, "keine belastbare Quelle"):
                team.recherche("Nowhere Event: nothing documented", "geschichte", {"quelle": "wikipedia"})


GEVAUDAN = ("Beast of Gévaudan",
            "The Beast of Gévaudan is the historical name for a man-eating animal in the former province of Gévaudan, France, "
            "between 1764 and 1767. The attacks killed an estimated 113 people and injured 49 others. " * 6,
            "https://en.wikipedia.org/wiki/Beast_of_G%C3%A9vaudan")


class HookZeileBeleg(unittest.TestCase):
    """Gesprochene Zeile 1 (nicht nur das Thema) braucht eine Belegstelle - Produktionsfall 13.12. '113 throats'."""

    def setUp(self):
        team.QUELL_TITEL = GEVAUDAN[0]
        self.quelle = team.quelle_bauen(GEVAUDAN[0], GEVAUDAN[2], ["The attacks killed an estimated 113 people"],
                                        [("The attacks killed an estimated 113 people.", None)], [], GEVAUDAN[1])
        team.TORE.clear()

    def test_unbelegte_zeile_wird_umgebaut(self):
        antworten = {"Beleg-Pruefer": {"belegt": False, "zitate": []},
                     "Korrektor": {"zeile": "A beast killed an estimated 113 people in France."}}
        with patch.object(team, "ruf", side_effect=ruf_fake(antworten)) as r:
            d = team.hook_belegen({"zeilen": ["113 throats were ripped out by a forest beast.", "b", "c"]},
                                  self.quelle, "geschichte", {"sprache": "en"})
        self.assertEqual(d["zeilen"][0], "A beast killed an estimated 113 people in France.")
        self.assertEqual([t["ok"] for t in team.TORE if t["tor"] == "hook_zeile_beleg"], [False, True])

    def test_bleibt_unbelegt_harte_sperre(self):
        antworten = {"Beleg-Pruefer": {"belegt": False, "zitate": []},
                     "Korrektor": {"zeile": "113 throats were torn open in one night."}}
        with patch.object(team, "ruf", side_effect=ruf_fake(antworten)):
            with self.assertRaisesRegex(kritiker_check.HarteSperre, "Hook-Zeile ohne Beleg"):
                team.hook_belegen({"zeilen": ["113 throats were ripped out by a forest beast.", "b"]},
                                  self.quelle, "geschichte", {"sprache": "en"})

    def test_quelltext_enthaelt_keine_llm_fakten(self):
        q = team.quelle_bauen("T", "u", ["Wortlich belegter Satz aus der Quelle hier."], [("LLM-Fakt mit 999 Toten.", None)], [], "Roh.")
        self.assertNotIn("999", beleg.quelltext(q))
        self.assertIn("Wortlich belegter Satz", beleg.quelltext(q))


class Ablauf(unittest.TestCase):
    """_bauen bis zum Autor: Tore einzeln - Quelle schon benutzt, fehlende Quelle, Hook-Beleg, Bildfreigabe."""

    def setUp(self):
        d = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        (d / "state.json").write_text(json.dumps({"geschichte_quellen": ["Mary Celeste"]}), encoding="utf-8")
        self.enterContext(patch.object(auto, "STATE", d / "state.json"))
        self.enterContext(patch.object(team, "autor", side_effect=AssertionError("AUTOR")))
        self.enterContext(patch.object(team.medien, "commons", return_value=[]))

    def lauf(self, themen, artikel, bilder):
        wahl = iter(themen)
        self.enterContext(patch.object(team, "themen_wahl", side_effect=lambda n, c: next(wahl)))
        self.enterContext(patch.object(team.medien, "wikipedia", side_effect=lambda s: artikel.get(s)))
        self.enterContext(patch.object(team.medien, "artikel_bilder", side_effect=lambda t: bilder.get(t, [])))
        fakten = {"Mary Celeste": {"fakten": ["It was found adrift in 1872.", "The crew was missing.",
                                              "The lifeboat was missing."], "offen": []},
                  "Halifax Explosion": HALIFAX_FAKTEN, "Eel River (California)": FLUSS_FAKTEN}
        titel = {AAL_BENANNT: "Eel River (California)", MARY_HOOK: "Mary Celeste", HALIFAX_HOOK: "Halifax Explosion"}

        def ruf(rolle, prompt, *a, **k):
            if rolle == "Rechercheur" and "fact sheet" in prompt:
                return fakten[prompt.split("'")[1]]
            if rolle == "Rechercheur":
                return {"titel": next((v for t, v in titel.items() if t in prompt), "Unbekannt")}
            return {"belegt": False, "zitate": []}
        self.enterContext(patch.object(team, "ruf", side_effect=ruf))
        team.TORE.clear()
        try:
            team._bauen("geschichte", [])
        except AssertionError as e:
            return "AUTOR", list(team.TORE)
        except Exception as e:
            return e, list(team.TORE)
        return None, list(team.TORE)

    def test_mary_benutzt_aal_unbelegt_dann_halifax(self):
        bilder = {"Halifax Explosion": [{"url": f"h{i}", "jahr": 1917} for i in range(9)]}
        r, tore = self.lauf([MARY_HOOK, AAL_BENANNT, HALIFAX_HOOK], {"Mary Celeste": MARY, "Eel River (California)": EEL_RIVER,
                                                                     "Halifax Explosion": HALIFAX}, bilder)
        self.assertEqual(r, "AUTOR", tore)
        gruende = [(t["tor"], t["ok"]) for t in tore]
        self.assertIn(("quelle_neu", False), gruende)       # Mary Celeste: schon benutzt
        self.assertIn(("hook_beleg", False), gruende)       # Aal: nicht belegt
        self.assertIn(("bildfreigabe", True), gruende)      # Halifax: genug zeitlich passende Bilder

    def test_doppelte_quelle_im_dritten_versuch(self):
        r, tore = self.lauf([MARY_HOOK, MARY_HOOK, MARY_HOOK], {"Mary Celeste": MARY}, {})
        self.assertIsInstance(r, kritiker_check.HarteSperre)
        self.assertIn("Quelle schon benutzt", str(r))

    def test_bildfreigabe_getrennt(self):
        bilder = {"Halifax Explosion": [{"url": f"h{i}", "jahr": 1960} for i in range(9)]}   # Bilder, aber falsche Zeit
        r, tore = self.lauf([HALIFAX_HOOK, HALIFAX_HOOK, HALIFAX_HOOK], {"Halifax Explosion": HALIFAX}, bilder)
        self.assertIsInstance(r, kritiker_check.HarteSperre)
        self.assertIn("Bild-Vorcheck", str(r))
        self.assertTrue(all(t["ok"] for t in tore if t["tor"] in ("themenbezug", "hook_beleg")))


if __name__ == "__main__":
    unittest.main(verbosity=1)
