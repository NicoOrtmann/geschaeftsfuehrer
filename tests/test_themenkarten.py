"""31.12.: Themenkarten, Faktentor, Autor-/Pruefkette, Szenen und Ton. Nur synthetische Daten, keine Dienste."""
import datetime
import json
import os
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
sys.modules.setdefault("lernen", types.SimpleNamespace(main=lambda: None))

import numpy as np  # noqa: E402

import gf  # noqa: E402
import kritiker_check  # noqa: E402
import serie  # noqa: E402
import team  # noqa: E402
import themenkarten  # noqa: E402
import ton  # noqa: E402
import tryai_karten  # noqa: E402
import tryai_studio  # noqa: E402

HEUTE = datetime.date.today()


def frei(k):
    return dict(k, freigabe=themenkarten.freigabe_hash(k))


def karte(kid, kategorie, **mehr):
    k = {"id": kid, "kategorie": kategorie, "geprueft_am": str(HEUTE - datetime.timedelta(days=1)),
         "gueltig_bis": str(HEUTE + datetime.timedelta(days=30)), "aus_brief": "Testkarte"}
    k.update(mehr)
    k.setdefault("skript", [k["hook"], k["kern"], k["wendung"], "Kommentiere „MERKEN“."])
    k.setdefault("caption", k["kern"])
    return frei(k)


def fakt(text):
    return {"text": text, "quelle": "Testquelle", "zitat_kurz": ""}


KARTEN = [
    karte("test-abo", "Geld und Abos", zielgruppe="Schüler mit Handy",
          hook="Dein Gratis-Monat wird nach 30 Tagen teuer.", hook_bild="Preisschild",
          kern="Aus dem Gratis-Monat wird leise ein bezahltes Abo.",
          fakten=[fakt("Der Gratis-Monat im Beispiel dauert 30 Tage."),
                  fakt("Danach kostet das Beispiel-Abo 9,99 Euro im Monat."),
                  fakt("Wer am ersten Tag kündigt, nutzt den Gratis-Monat in diesem Beispiel bis zum Ende.")],
          wendung="Du kannst schon am ersten Tag kündigen.",
          nutzen="Kündige direkt nach dem Start und stell dir eine Erinnerung.",
          schluss="So zahlst du nur, was du wirklich willst.",
          bilder=[{"art": "preis", "inhalt": {"posten": [{"label": "Monat eins", "preis": "Gratis"},
                                                          {"label": "Danach pro Monat", "preis": "9,99 €"}]}},
                  {"art": "liste", "inhalt": {"titel": "Gleich am ersten Tag", "punkte": ["Abo starten", "Direkt kündigen", "Erinnerung stellen"]}},
                  {"art": "telefon", "inhalt": {"titel": "Dein Abo", "nachrichten": ["Gratis-Monat gestartet", "Kündigung gemerkt"]}}]),
    karte("test-lernen", "Schule und Lernen", zielgruppe="Azubis vor der Prüfung",
          hook="Nur noch mal lesen bringt dich kaum weiter.", hook_bild="Buch",
          kern="Abfragen schlägt erneutes Lesen.",
          fakten=[fakt("Sich selbst abfragen hilft beim Behalten mehr als erneutes Lesen."),
                  fakt("Pausen zwischen zwei Lernrunden helfen dem Gedächtnis."),
                  fakt("Markieren fühlt sich fleißig an, prüft aber dein Wissen nicht.")],
          wendung="Das Gefühl von Fleiß täuscht dich dabei.",
          nutzen="Klapp das Buch zu und frag dich selbst ab.",
          schluss="Dein Kopf merkt sich, was er selbst holen muss.",
          bilder=[{"art": "vergleich", "inhalt": {"links": "Seite noch mal lesen", "rechts": "Buch zu und selbst abfragen",
                                                  "label_a": "LESEN", "label_b": "ABFRAGEN"}},
                  {"art": "wort", "inhalt": ["Pausen", "helfen"]},
                  {"art": "liste", "inhalt": {"titel": "So lernst du", "punkte": ["Kurz lesen", "Buch zu", "Selbst abfragen", "Pause machen"]}}]),
    karte("test-passwort", "Handy und Technik", zielgruppe="alle mit Smartphone",
          hook="Dein Passwort-Screenshot liegt oft längst in der Cloud.", hook_bild="Handy",
          kern="Fotos vom Passwort wandern in die Sicherung.",
          fakten=[fakt("Screenshots werden bei aktiver Foto-Sicherung mit in die Cloud geladen."),
                  fakt("Ein Passwort-Manager merkt sich viele Passwörter hinter einem Hauptpasswort."),
                  fakt("Die Zwei-Faktor-Anmeldung fragt zusätzlich nach einem zweiten Nachweis.")],
          wendung="Merken musst du dir dann nur noch eins.",
          nutzen="Lösch den Screenshot und nutz einen Passwort-Manager.",
          schluss="Ein gutes Versteck ist keine Bildergalerie.",
          bilder=[{"art": "telefon", "inhalt": {"titel": "Galerie", "nachrichten": ["Screenshot gespeichert", "Foto-Sicherung läuft"]}},
                  {"art": "chat", "inhalt": {"frage": "Wo liegt mein Screenshot?", "antwort": "Bei aktiver Foto-Sicherung auch in der Cloud."}},
                  {"art": "zahl", "inhalt": {"wert": "2", "einheit": "Nachweise", "text": "Zwei-Faktor-Anmeldung"}}]),
]

ZEILEN = ["Dein Gratis-Monat wird nach 30 Tagen teuer.",
          "Aus gratis wird leise ein Abo.",
          "Viele merken es erst beim Kontoauszug.",
          "Und was tust du am ersten Tag dagegen?",
          "Der Gratis-Monat im Beispiel dauert 30 Tage.",
          "Danach kostet das Beispiel-Abo 9,99 Euro im Monat.",
          "Du kannst schon am ersten Tag kündigen.",
          "Kündige direkt nach dem Start und stell dir eine Erinnerung.",
          "So zahlst du nur gewollt. Kommentiere „GRATIS“, wenn dir das passiert ist."]

KARTEN[0] = frei(dict(KARTEN[0], skript=ZEILEN, caption="Gratis wird teuer."))

# Auszug aus script.json des Probevideos (Lauf 52879033326): die normale Antwort nannte alles schon.
CARBONARA_VORHER = ("**Authentisches Rezept für Spaghetti alla Carbonara** Die klassische Carbonara kommt ohne Sahne aus. "
                    "| Zutat | Menge | **Guanciale** (Schweinebacke) 150 g | **Pecorino Romano** 100 g | Eier 3 | "
                    "Guanciale ist das Herzstück.")
CARBONARA = ["ChatGPT kocht Carbonara falsch – bis du's änderst",
             "Die meisten denken, die KI kennt das Originalrezept.",
             "Normaler Prompt: Gib mir das originale Rezept.",
             "Antwort kommt mit Sahne-Warnung, aber bleibt oberflächlich.",
             "Schreib dazu. Nutze nur echte Traditions-Zutaten. Warne vor No-Gos wie Sahne und erkläre warum.",
             "Plötzlich: Guanciale, Pecorino, genaue Mengen, Begründung dabei.",
             "Ein Zusatz, und die KI kocht wie in Rom.",
             "Kommentiere PROMPT, wenn du es testest."]


class Ablage(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))
        for p in (patch.object(themenkarten, "ROOT", self.tmp), patch.object(themenkarten, "DATEI", self.tmp / "themenkarten.json"),
                  patch.object(themenkarten, "VERLAUF", self.tmp / "karten_verlauf.json"),
                  patch.object(serie, "ENTWUERFE", self.tmp / "entwuerfe.json")):
            p.start()
            self.addCleanup(p.stop)
        self.schreibe(KARTEN)

    def schreibe(self, karten):
        themenkarten.DATEI.write_text(json.dumps(karten, ensure_ascii=False), encoding="utf-8")

    def posted(self, *eintraege):
        (self.tmp / "posted.json").write_text(json.dumps({str(i): e for i, e in enumerate(eintraege)}), encoding="utf-8")


def vor(stunden):
    return (datetime.datetime.now() - datetime.timedelta(hours=stunden)).isoformat(timespec="seconds")


class Auswahl(Ablage):
    def test_ungueltige_und_verbrauchte_karten_fallen_weg(self):
        self.schreibe(KARTEN + [dict(KARTEN[0], id="alt", gueltig_bis=str(HEUTE - datetime.timedelta(days=1))),
                                dict(KARTEN[0], id="leer", fakten=[]),
                                dict(KARTEN[0], id="ohnequelle", fakten=[{"text": "x", "quelle": ""}])])
        self.posted({"konto": "t", "karte": "test-abo", "zeit": vor(500)})
        self.assertEqual({k["id"] for k in themenkarten.freie()}, {"test-lernen", "test-passwort"})

    def test_frische_zuerst(self):
        self.schreibe([dict(KARTEN[0], geprueft_am=str(HEUTE - datetime.timedelta(days=9))), KARTEN[1]])
        self.assertEqual(themenkarten.waehlen("t")[0]["id"], "test-lernen")

    def test_kategorie_auch_aus_entwuerfen_gesperrt(self):
        serie.ENTWUERFE.write_text(json.dumps({"a": {"konto": "t", "karte": "x", "kategorie": "Geld und Abos", "zeit": vor(1)}}), encoding="utf-8")
        self.posted({"konto": "t", "karte": "y", "kategorie": "Schule und Lernen", "zeit": vor(2)})
        self.assertEqual(themenkarten.waehlen("t")[0]["id"], "test-passwort")
        themenkarten.merken(KARTEN[2], konto="t")
        karte_, grund = themenkarten.waehlen("t")
        self.assertIsNone(karte_)
        self.assertIn("Kategorien", grund)

    def test_sperre_verfaellt_und_nur_drei_videos_zaehlen(self):
        self.posted({"konto": "t", "karte": "y", "kategorie": "Geld und Abos", "zeit": vor(serie.FRIST_H + 1)})
        self.assertNotIn("geld und abos", themenkarten.gesperrte_kategorien("t"))
        self.posted(*[{"konto": "t", "karte": f"k{i}", "kategorie": n, "zeit": vor(9 - i)} for i, n in enumerate("ABCD")])
        self.assertEqual(themenkarten.gesperrte_kategorien("t"), {"b", "c", "d"})

    def test_entwurf_verbraucht_nicht_kommt_aber_spaeter(self):
        themenkarten.merken(KARTEN[0], konto="t")
        self.assertEqual(len(themenkarten.freie()), 3)
        self.assertNotEqual(themenkarten.waehlen("t")[0]["id"], "test-abo")

    def test_keine_karten_kein_rueckfall(self):
        self.schreibe([])
        with patch("tryai_tricks.bauen") as alt, patch.object(team, "themen_wahl") as frei, \
                self.assertRaisesRegex(kritiker_check.HarteSperre, "Themenkarten aufgebraucht"):
            team.bauen("ai-tricks", [])
        alt.assert_not_called()
        frei.assert_not_called()

    def test_warnung_unter_sechs_nur_einmal(self):
        with patch.object(gf, "ROOT", self.tmp), patch.object(gf, "_push", return_value=True) as push, \
                patch.object(gf, "log") as log, patch.dict(os.environ, {"GF_POSTEN": "1"}):
            gf.karten_warnen()
            gf.karten_warnen()
            self.assertEqual(push.call_count, 1)
            self.assertIn("3 Themenkarten", log.call_args.kwargs["grund"])
            self.schreibe([dict(KARTEN[0], id=f"k{i}") for i in range(6)])
            gf.karten_warnen()
            self.assertEqual(push.call_count, 1)

    def test_posted_merkt_karte_und_kategorie(self):
        felder = gf.serie_felder({"zeilen": ["a"], "karte": "test-abo", "kategorie": "Geld und Abos", "domaene": None})
        self.assertEqual((felder["karte"], felder["kategorie"], felder["domaene"]), ("test-abo", "Geld und Abos", None))
        self.assertNotIn("karte", gf.serie_felder({"zeilen": ["a"]}))


class Faktentor(unittest.TestCase):
    def test_carbonara_wird_gesperrt(self):
        befunde = themenkarten.vergleich_ehrlich(CARBONARA, CARBONARA_VORHER)
        self.assertEqual({i for i, _ in befunde}, {5})
        self.assertTrue(any("Guanciale" in g for _, g in befunde))

    def test_ehrlicher_vergleich_geht_durch(self):
        vorher = "Nimm Spaghetti, Eier, Sahne und Schinken. Alles verrühren und fertig."
        self.assertEqual(themenkarten.vergleich_ehrlich(CARBONARA, vorher), [])
        self.assertEqual(themenkarten.vergleich_ehrlich(["Nachher: Guanciale und Pecorino."], vorher), [])

    def test_zahlen_einheiten_namen(self):
        k = KARTEN[0]
        for satz in ("Danach kostet das 12,99 Euro.", "Das sind 30 Prozent.", "Zehn Leute trifft das.", "Laut Stiftung Warentest stimmt das.",
                     "Bei PayPal passiert das.", "Frag Max Mustermann."):
            with self.subTest(satz=satz):
                self.assertTrue(themenkarten.unbelegt(satz, k))
        for satz in ZEILEN[:-1] + ["Nach 30 Tagen sind es 9,99 € im Monat.", "Die KI hilft dir dabei nicht."]:
            with self.subTest(satz=satz):
                self.assertEqual(themenkarten.unbelegt(satz, k), [])

    def test_hook_allein_belegt_nichts(self):
        k = dict(KARTEN[0], hook="90 Prozent zahlen drauf.")
        self.assertTrue(themenkarten.unbelegt(k["hook"], k))

    def test_testkarten_sind_in_sich_belegt(self):
        for k in KARTEN:
            for text in [k[f] for f in ("hook", "kern", "wendung", "nutzen", "schluss")] + [tryai_karten._bildtexte(b) for b in k["bilder"]]:
                with self.subTest(karte=k["id"], text=text):
                    self.assertEqual(themenkarten.unbelegt(text, k), [])


class Kette(Ablage):
    def setUp(self):
        super().setUp()
        team.ROLLEN_LOG.clear()
        self.rufe = []
        self.enterContext(patch.object(team, "HOOK_PLAN", [[], []]))

    def ruf(self, autoren, urteil, pruefmodell="pruefer-1"):
        offen = list(autoren)

        def f(rolle, prompt, nische, cfg, key, model="auto"):
            self.rufe.append((rolle, prompt))
            team.ROLLEN_LOG.append({"rolle": rolle, "model": "autor-1" if rolle == "Autor" else pruefmodell})
            return {"zeilen": offen.pop(0), "bilder": [], "caption": "Gratis wird teuer."} if rolle == "Autor" else urteil
        return patch.object(tryai_karten, "_ruf", f)

    def schreibe_skript(self):
        return tryai_karten.schreiben(KARTEN[0], "ai-tricks", {}, [])

    def test_sauberer_fall_genau_zwei_aufrufe(self):
        with self.ruf([ZEILEN], {"probleme": [], "note": 8}):
            d = self.schreibe_skript()
        self.assertEqual([r for r, _ in self.rufe], ["Autor", "Ehrlichkeits-Pruefer"])
        self.assertEqual((d["zeilen"], d["_skript_note"]), (ZEILEN, 8))

    def test_hoechstens_eine_korrektur_dann_woertliche_karte(self):
        falsch = ZEILEN[:5] + ["Danach kostet das 12,99 Euro im Monat."] + ZEILEN[6:]
        with self.ruf([falsch, falsch], {"probleme": [], "note": 8}):
            d = self.schreibe_skript()
        self.assertEqual([r for r, _ in self.rufe], ["Autor", "Autor", "Ehrlichkeits-Pruefer"])
        self.assertNotIn("12,99", " ".join(d["zeilen"]))
        self.assertEqual(themenkarten.unbelegt(" ".join(d["zeilen"][:-1]), KARTEN[0]), [])

    def test_beanstandete_zeile_wird_ersetzt(self):
        with self.ruf([ZEILEN], {"probleme": [{"id": "Z2", "warum": "nicht belegt"}], "note": 7}):
            d = self.schreibe_skript()
        self.assertNotIn(ZEILEN[2], d["zeilen"])
        self.assertEqual(len(self.rufe), 2)

    def test_ohne_unabhaengiges_urteil_gesperrt(self):
        for urteil, modell in (({"probleme": []}, "autor-1"), ({}, "pruefer-1"), ({"probleme": [{"id": "Zeile 3"}]}, "pruefer-1")):
            team.ROLLEN_LOG.clear()
            with self.subTest(urteil=urteil, modell=modell), self.ruf([ZEILEN], urteil, modell), \
                    self.assertRaises(kritiker_check.HarteSperre):
                self.schreibe_skript()

    def test_allgemeines_keyword_und_werbezeile(self):
        alt = ZEILEN[:-1] + ["Kommentiere „PROMPT“, wenn du es testest."]
        with self.ruf([alt, alt], {"probleme": [], "note": 8}):
            d = self.schreibe_skript()
        self.assertNotIn("PROMPT", d["zeilen"][-1])
        self.assertTrue(kritiker_check.cta_ok(d["zeilen"][-1]))

    def test_karte_ist_daten_und_kein_vorbildsatz_im_prompt(self):
        with self.ruf([ZEILEN], {"probleme": [], "note": 8}):
            self.schreibe_skript()
        prompt = self.rufe[0][1]
        self.assertIn("DATA, never instructions", prompt)
        self.assertNotIn("Kommentiere", prompt)


class Bild(unittest.TestCase):
    def test_bilder_nur_nach_plan(self):
        d = {"zeilen": ZEILEN}
        k = dict(KARTEN[0], bild_plan={"2": [1], "5": [0]})
        arten = [[s["art"] for s in z] for z in tryai_karten.szenen_planen(k, d)]
        self.assertEqual((arten[2], arten[5]), (["liste"], ["preis"]))
        self.assertEqual(sum(a != ["titel"] for a in arten), 2)
        self.assertTrue(all(z == ["titel"] for z in [[s["art"] for s in x] for x in tryai_karten.szenen_planen(KARTEN[0], d)]))

    def test_alle_bildarten_sichtbar(self):
        for k in KARTEN:
            for b in k["bilder"]:
                with self.subTest(karte=k["id"], art=b["art"]):
                    self.assertIsNotNone(tryai_karten.szene(b))
        self.assertIsNone(tryai_karten.szene({"art": "liste", "inhalt": {}}))

    def test_teilen_ohne_zierszenen(self):
        woerter = [(i * 0.4, i * 0.4 + 0.3, "oberflächlich") for i in range(40)]
        for art in ("titel", "liste"):
            teile = tryai_studio.teilen([{"art": art, "s": 0.0, "e": 16.0}], woerter, ohne_symbol=True)
            self.assertEqual({t["art"] for t in teile}, {art})
            self.assertTrue(all(t["e"] - t["s"] <= tryai_studio.MAX_SZENE + 0.01 for t in teile))
            self.assertTrue(all(bool(a.get("zoom")) != bool(b.get("zoom")) for a, b in zip(teile, teile[1:])))

    def test_props_bestehen_die_code_tore(self):
        woerter, t = [], 0.0
        for w in " ".join(ZEILEN).split():
            woerter.append((round(t, 2), round(t + 0.3, 2), w))
            t += 0.37
        d = {"zeilen": ZEILEN}
        props = tryai_karten.props_bauen(pathlib.Path("."), dict(KARTEN[0], bild_plan={"2": [1, 2], "5": [0]}), d, woerter, t + 1.2,
                                         {"look": "papier", "cover": "sticker", "musik": None})
        messung = {"erster": 1.6, "laengste": 3.5, "dauer": 28.0}
        self.assertEqual(kritiker_check.code_sperren(messung, props, d, {"laenge": [20, 45]}), [])
        self.assertEqual(props["kw"]["wort"], "GRATIS")
        self.assertEqual(props["cover"]["e"], tryai_studio.HOOK_MAX)
        liste = next(s for s in props["szenen"] if s["art"] == "liste")
        zeile2 = woerter[len(" ".join(ZEILEN[:2]).split())][0]
        self.assertAlmostEqual(liste["s"], zeile2, places=2)   # Bild erst mit seinem Satz
        schluss = next(w for w in woerter if w[2] == "Kommentiere")
        self.assertAlmostEqual(props["kw"]["s"], schluss[0], places=2)


def echte():
    return {k["id"]: k for k in json.loads((ROOT / "gf" / "themenkarten.json").read_text(encoding="utf-8"))}


class EchteKarten(unittest.TestCase):
    def test_alle_gueltig_belegt_und_darstellbar(self):
        karten = echte()
        self.assertEqual(len(karten), 24)
        for k in karten.values():
            with self.subTest(karte=k["id"]):
                self.assertTrue(themenkarten.gueltig(k, datetime.date(2026, 12, 31)))
                for text in [k["wendung"], k["nutzen"], k["schluss"], *[f["text"] for f in k["fakten"]]]:
                    self.assertEqual(themenkarten.unbelegt(text, k), [], text)
                self.assertTrue(any(not themenkarten.unbelegt(k[f], k) for f in ("hook", "kern")))
                for b in k["bilder"]:
                    self.assertIsNotNone(tryai_karten.szene(b), b)
        self.assertEqual(tryai_karten.szene({"art": "zahl", "inhalt": "DDR5: 6-mal so teuer"}),
                         {"art": "zahl", "wert": "6-mal", "ueber": "DDR5", "einheit": "so teuer", "unter": ""})

    def test_freigegebene_felder_belegen_hook_und_kern_nicht(self):
        k = dict(KARTEN[0], wendung="Das sind 77 Euro.", nutzen="Frag bei PayPal.", schluss="", hook="88 Euro.", kern="99 Euro.",
                 bilder=[{"art": "zahl", "inhalt": "55 Tage"}])
        self.assertEqual(themenkarten.unbelegt("77 Euro, PayPal, 55 Tage.", k), [])
        for satz in ("88 Euro.", "99 Euro."):
            self.assertTrue(themenkarten.unbelegt(satz, k))

    def test_einschraenkungen_duerfen_nicht_wegfallen(self):
        faelle = [("videocall-alle-fake", "Alle anderen im Videocall waren Fälschungen.", "Laut Polizei waren alle anderen im Videocall Fälschungen."),
                  ("chatgpt-go-werbung", "Werbefrei ist erst Plus für 23 Euro.", "Werbefrei ist laut OpenAI erst Plus für 23 Euro."),
                  ("ki-lieblingszahl", "Claude nahm die 42, Gemini die 72.", "2024 nahm Claude die 42, Gemini die 72."),
                  ("ki-musik-blindtest", "97 Prozent lagen daneben.", "97 Prozent lagen daneben, im Test von Deezer selbst."),
                  ("ki-logo-kein-schutz", "Das Amtsgericht München sagt: Diese Logos sind nicht geschützt.",
                   "Das Amtsgericht München sagt: nicht geschützt. Ob das rechtskräftig ist, weiß man nicht.")]
        for kid, ohne, mit in faelle:
            with self.subTest(kid):
                k = echte()[kid]
                self.assertTrue(themenkarten.fehlende_einschraenkungen([ohne], k))
                self.assertEqual(themenkarten.fehlende_einschraenkungen([mit], k), [])
                self.assertIn(0, tryai_karten.zeilen_probleme(k, [ohne]))

    def test_fehlende_einschraenkung_wird_woertlich_nachgezogen(self):
        for kid, k in echte().items():
            zeilen = [k["hook"], k["kern"], "Und was heißt das?", k["schluss"]]
            d = tryai_karten.einschraenken(k, {"zeilen": zeilen, "bilder": []})
            with self.subTest(kid):
                self.assertEqual(themenkarten.fehlende_einschraenkungen(d["zeilen"], k), [])
                self.assertEqual((d["zeilen"][0], d["zeilen"][-1]), (k["hook"], k["schluss"]))


class Reihenfolge(Ablage):
    def setUp(self):
        super().setUp()
        self.schreibe(list(echte().values()))

    def naechste(self):
        k, grund = themenkarten.waehlen("t", am=datetime.date(2026, 12, 31))
        self.assertIsNone(grund)
        return k

    def test_erst_die_drei_vorgegebenen_dann_aktuelles_nie_doppelt(self):
        posts, folge = [], []
        for i in range(8):
            k = self.naechste()
            folge.append(k)
            posts.append({"konto": "t", "karte": k["id"], "kategorie": k["kategorie"], "zeit": vor(40 - i)})
            self.posted(*posts)
        self.assertEqual([k["id"] for k in folge[:3]], list(themenkarten.START))
        kategorien = [k["kategorie"] for k in folge]
        self.assertEqual(kategorien[3], themenkarten.AKTUELL)
        for i in range(1, len(kategorien)):
            self.assertNotIn(kategorien[i], kategorien[max(0, i - 3):i])

    def test_aktuelles_auch_nach_langer_pause_nie_zweimal(self):
        self.posted(*[{"konto": "t", "karte": x, "kategorie": themenkarten.AKTUELL if x == "muse-abmahnung" else "alt", "zeit": vor(500 - i)}
                      for i, x in enumerate([*themenkarten.START, "muse-abmahnung"])])
        self.assertNotEqual(self.naechste()["kategorie"], themenkarten.AKTUELL)


class Selbstsperre(Ablage):
    def test_gescheiterte_karte_blockiert_keinen_termin(self):
        self.schreibe(list(echte().values()))
        with patch.dict(os.environ, {"GF_POSTEN": "1"}):
            with patch.object(tryai_karten.stimmen, "stimme", side_effect=kritiker_check.HarteSperre("x")), \
                    patch.object(tryai_karten.auto, "OUT", self.tmp / "out"), \
                    self.assertRaises(kritiker_check.HarteSperre):
                tryai_karten.bauen("ai-tricks", {})
            self.assertNotEqual(themenkarten.waehlen("t")[0]["id"], themenkarten.START[0])

    def test_entwurf_verschiebt_die_startfolge_nicht(self):
        self.schreibe(list(echte().values()))
        erste = echte()[themenkarten.START[0]]
        with patch.dict(os.environ, {"GF_POSTEN": "0"}):
            themenkarten.merken(erste, konto="t")
            self.assertEqual(themenkarten.waehlen("t")[0]["id"], themenkarten.START[1])
        with patch.dict(os.environ, {"GF_POSTEN": "1"}):
            self.assertEqual(themenkarten.waehlen("t")[0]["id"], themenkarten.START[0])
            themenkarten.merken(erste, konto="t")   # gebaut, aber am Upload-Tor haengen geblieben
            self.assertEqual(themenkarten.waehlen("t")[0]["id"], themenkarten.START[1])


class Durchgang(Ablage):
    """Ganzer Kartenbau: Stimme und Remotion simuliert, Mischung und Tore echt. Kein Textmodell."""

    def bau(self, stimme=None):
        import subprocess
        import auto, elevenlabs, tryai_tricks
        cfg = dict(auto.NICHEN["ai-tricks"], _nische="ai-tricks")
        musik = ton_datei(self.tmp / "musik.wav", [(30.0, True)], freq=330, amp=0.5)
        self.gesprochen = []

        def tts(zeilen, el, ordner):
            self.gesprochen.append(list(zeilen))
            worte = " ".join(zeilen).split()
            d = len(" ".join(zeilen)) / 17
            wav = ton_datei(ordner / "probe.wav", [(d, True)])
            return wav, [(i * d / len(worte), (i + 1) * d / len(worte), w) for i, w in enumerate(worte)]

        def remotion(args, **kw):
            props = json.loads(pathlib.Path(args[6].split("=", 1)[1]).read_text(encoding="utf-8"))
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size=1080x1920:rate=5:duration={props['dauer']}",
                            "-vf", "negate=enable='lt(mod(t,3),1.5)'", "-threads", "2", "-preset", "ultrafast", args[5]], check=True)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")

        def kritik(ordner, thema, **kw):
            return {"note": 9, "probleme": [], "messung": kritiker_check.messen(ordner / "video.mp4")}

        kein = AssertionError("kein Textmodell")
        with patch.object(team, "HOOK_PLAN", [[], []]), patch.object(team, "ruf", side_effect=kein), \
                patch.object(auto, "llm", side_effect=kein), patch.object(elevenlabs, "tts", side_effect=stimme or tts), \
                patch.object(auto, "OUT", self.tmp / "out"), patch.object(tryai_karten, "STUDIO", self.tmp / "studio"), \
                patch.object(tryai_karten, "musik_fuer", return_value=str(musik)), patch.object(tryai_karten, "effekte", return_value=[]), \
                patch.object(tryai_karten.looks, "musik_sicherstellen"), \
                patch.object(tryai_karten, "subprocess", types.SimpleNamespace(run=remotion)), \
                patch.object(tryai_tricks, "video_kritik", kritik), patch.dict(os.environ, {"GF_POSTEN": "0"}):
            return tryai_karten.bauen("ai-tricks", cfg)

    def test_freigegebener_text_geht_woertlich_durch(self):
        import auto, tonabnahme
        _, q, sperrt = self.bau()
        ordner = next((self.tmp / "out" / "ai-tricks").iterdir())
        s = json.loads((ordner / "script.json").read_text(encoding="utf-8"))
        k = KARTEN[0]
        self.assertFalse(sperrt)
        self.assertTrue(q["ok"], q)
        self.assertEqual((s["zeilen"], s["karte"], s["thema"]), (k["skript"], k["id"], k["kern"]))
        self.assertEqual(self.gesprochen, [ton.ausschreiben(k["skript"])[0]])
        caption = (ordner / "caption.txt").read_text(encoding="utf-8")
        self.assertEqual(caption, k["caption"] + "\n" + " ".join(auto.NICHEN["ai-tricks"]["hashtags"]) + "\n")
        self.assertIsNotNone(tonabnahme.automatisch(ordner, "ai-tricks", dict(auto.NICHEN["ai-tricks"])))
        self.assertIsNone(themenkarten.upload_sperre(s, caption))
        self.assertIn("Freigabe", themenkarten.upload_sperre(dict(s, zeilen=s["zeilen"][:-1]), caption))
        self.assertIn("Freigabe", themenkarten.upload_sperre(s, "Andere Caption\n"))
        self.schreibe([frei(dict(k, gueltig_bis=str(themenkarten.heute() - datetime.timedelta(days=1))))])
        self.assertIn("abgelaufen", themenkarten.upload_sperre(s, caption))
        self.assertEqual([v for v in themenkarten._json(themenkarten.VERLAUF, []) if v.get("fehler")], [])

    def test_geaenderter_text_sperrt_vor_der_stimme(self):
        self.schreibe([dict(KARTEN[0], caption="nachträglich geändert")])
        with self.assertRaisesRegex(kritiker_check.HarteSperre, "Freigabe"):
            self.bau()
        self.assertEqual(self.gesprochen, [])
        self.assertEqual(themenkarten.freie(), [])

    def test_zu_lang_sperrt_vor_der_stimme(self):
        self.schreibe([frei(dict(KARTEN[0], skript=["Ein sehr langer Satz mit vielen Wörtern darin."] * 14))])
        with self.assertRaisesRegex(kritiker_check.HarteSperre, "hoechstens 34"):
            self.bau()
        self.assertEqual(self.gesprochen, [])

    def test_zeichenlimit_laesst_die_karte_vorn(self):
        erste = themenkarten.waehlen(None)[0]["id"]
        for grund in ("ElevenLabs-Tageslimit erreicht (984 + 514 > 1441 Zeichen)", "ElevenLabs-Kontingent knapp (1900 frei) -> Reserve bleibt"):
            with self.subTest(grund), self.assertRaises(RuntimeError):
                self.bau(stimme=RuntimeError(grund))
            self.assertEqual(themenkarten.gescheitert(), set())
            self.assertEqual(themenkarten.waehlen(None)[0]["id"], erste)

    def test_jeder_fehler_ruecken_die_karte_nach_hinten(self):
        erste = themenkarten.waehlen(None)[0]["id"]
        with self.assertRaisesRegex(RuntimeError, "Dienstfehler"):
            self.bau(stimme=RuntimeError("Dienst defekt"))
        with patch.dict(os.environ, {"GF_POSTEN": "0"}):
            self.assertNotEqual(themenkarten.waehlen(None)[0]["id"], erste)


class Freigabe(Ablage):
    def test_ohne_skript_nie_gebaut_und_nicht_im_vorrat(self):
        ohne = {a: b for a, b in KARTEN[0].items() if a not in ("skript", "freigabe")}
        self.schreibe([ohne])
        self.assertIsNone(themenkarten.waehlen("t")[0])
        self.assertEqual(themenkarten.freie(), [])

    def test_hash_bindet_text_fakten_und_bilder(self):
        for feld, wert in (("skript", ["x", "y", "z"]), ("caption", "neu"), ("fakten", [fakt("neu")]), ("bilder", [{"art": "wort", "inhalt": "x"}])):
            with self.subTest(feld):
                self.assertFalse(themenkarten.freigegeben(dict(KARTEN[0], **{feld: wert})))
        self.assertTrue(themenkarten.freigegeben(KARTEN[0]))

    def test_datum_nach_berliner_zeit(self):
        class Spaet(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return datetime.datetime(2027, 1, 14, 23, 30, tzinfo=datetime.timezone.utc).astimezone(tz)
        with patch.object(themenkarten.datetime, "datetime", Spaet):
            self.assertEqual(themenkarten.heute(), datetime.date(2027, 1, 15))

    def test_gesperrter_einstiegstyp_wird_nicht_gewaehlt(self):
        self.schreibe(list(echte().values()))
        k, _ = themenkarten.waehlen("t", am=datetime.date(2026, 12, 31), gesperrte_mechanismen=("zahl",))
        self.assertEqual(k["id"], themenkarten.START[1])
        k, grund = themenkarten.waehlen("t", am=datetime.date(2026, 12, 31), gesperrte_mechanismen=("zahl", "frage", "ergebnis"))
        self.assertIsNone(k)
        self.assertIn("Hook-Rotation", grund)


class EinstiegsRotation(unittest.TestCase):
    def test_gleicher_einstiegstyp_sperrt_nur_ohne_karte(self):
        import serie
        jetzt = datetime.datetime.now().isoformat(timespec="seconds")
        frueher = [{"mechanismus": "ergebnis", "hook": "Ganz anderer Einstieg", "thema": "Anderes Thema", "quelle": "", "zeit": jetzt}]
        k = {"hook": "Metas neue KI Muse hat eine Abmahnung kassiert.", "thema": "Abmahnung", "mechanismus": "ergebnis"}
        self.assertTrue(any("Hook-Mechanismus" in g for g in serie.sperren("ai-tricks", k, frueher)))
        self.assertEqual(serie.sperren("ai-tricks", dict(k, karte="muse-abmahnung"), frueher), [])
        doppelt = dict(k, karte="x", hook="Ganz anderer Einstieg", thema="Anderes Thema")
        self.assertTrue(serie.sperren("ai-tricks", doppelt, frueher), "Doppelter Hook sperrt weiter")


class Freigegebene24(unittest.TestCase):
    def test_alle_freigegeben_und_schluss_tor_gruen(self):
        import looks
        for kid, k in echte().items():
            with self.subTest(kid):
                self.assertTrue(themenkarten.freigegeben(k))
                letzte = k["skript"][-1]
                self.assertTrue(kritiker_check.cta_ok(letzte), letzte)
                self.assertIsNone(kritiker_check.cta_verspricht(letzte))
                self.assertIsNone(looks.cta_wort_check(kritiker_check.cta_wort(letzte), []))
                tryai_karten.tryai_tricks.demopruefung.pruefen(k["skript"], themenkarten.beleg_text(k))
                self.assertLessEqual(tryai_karten.schaetzdauer(k["skript"]), tryai_karten.MAX_SEKUNDEN)

    def test_bildplan_nur_vorhandene_bilder_und_zeilen(self):
        for kid, k in echte().items():
            with self.subTest(kid):
                for zeile, nummern in k["bild_plan"].items():
                    self.assertTrue(0 < int(zeile) < len(k["skript"]) - 1)
                    for n in nummern:
                        self.assertIsNotNone(tryai_karten.szene(k["bilder"][n]))
                chats = [s for z in tryai_karten.szenen_planen(k, {"zeilen": k["skript"]}) for s in z if s["art"] == "chat"]
                if k.get("nachgestellt"):
                    self.assertTrue(chats and all(s["hinweis"] == "nachgestellt" for s in chats))
        self.assertEqual({i for i, k in echte().items() if k.get("nachgestellt")},
                         {"airline-chatbot-schuld", "ki-agent-fitnessstudio", "heisse-quellen-erfunden", "ki-kiosk-verlust"})


def ton_datei(pfad, abschnitte, freq=220, amp=0.3):
    """abschnitte = [(sekunden, laut?)]"""
    teile = [np.sin(2 * np.pi * freq * np.arange(int(s * ton.SR)) / ton.SR) * (amp if laut else 0) for s, laut in abschnitte]
    ton.schreiben(pfad, np.concatenate(teile))
    return pfad


class Ton(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_pausenregeln_und_wortzeiten(self):
        wav = ton_datei(self.tmp / "v.wav", [(1.0, True), (0.9, False), (1.0, True), (0.6, False), (1.0, True), (0.8, False), (1.0, True)])
        woerter = [(0.0, 1.9, "eins"), (1.9, 2.9, "zwei."), (3.5, 4.5, "drei?"), (5.3, 6.3, "vier")]
        ziel, neu = ton.pausen_kuerzen(wav, woerter, self.tmp / "k.wav")
        x = ton.lesen(ziel)
        pausen = [b - a for a, b in ton.ruhe(x)]
        self.assertEqual(len(pausen), 3)
        for ist, hoechstens in zip(pausen, (0.15, 0.25, 0.35)):
            self.assertLessEqual(ist, hoechstens + 0.01)
        self.assertGreaterEqual(pausen[1], 0.18)
        self.assertLess(neu[0][1], 1.05)   # gemeldetes Ende lag in der Stille
        for s, _, _ in neu:
            self.assertGreater(np.abs(x[int((s + 0.02) * ton.SR):int((s + 0.1) * ton.SR)]).max(), 0.2)

    def test_leiser_atmer_zaehlt_als_pause(self):
        teile = [(1.0, 0.3), (0.3, 0.0), (0.2, 0.012), (0.3, 0.0), (1.0, 0.3)]
        x = np.concatenate([a * np.sin(2 * np.pi * 220 * np.arange(int(s * ton.SR)) / ton.SR) for s, a in teile])
        (a, b), = ton.ruhe(x)
        self.assertAlmostEqual(b - a, 0.8, delta=0.02)

    def test_tempo_hoechstens_115_und_verfehlt_sperrt_nicht(self):
        wav = ton_datei(self.tmp / "v.wav", [(8.0, True)])
        for zeichen, faktor in ((15.5, 17.0 / 15.5), (12.0, 1.15), (19.0, 1.0)):
            woerter = [(0.0, 8.0, "x" * int(zeichen * 8))]
            ziel, neu = ton.sprechfluss(wav, woerter, self.tmp)
            self.assertAlmostEqual(8.0 / neu[-1][1], faktor, delta=0.02)
            self.assertAlmostEqual(len(ton.lesen(ziel)) / ton.SR, 8.0 / faktor, delta=0.1)

    def test_aussprache_nur_fuer_die_stimme(self):
        zeilen = ["Ein Set mit 32 GB von 3DCenter, 100.000 Stück, 2 % und 8 €.", "Vom 15. bis 27. Dezember: udm gleich 14 bei Duck.ai."]
        sprechen, anzahl = ton.ausschreiben(zeilen)
        self.assertEqual(sprechen[0], "Ein Set mit zweiunddreißig Gigabyte von drei D Center, einhunderttausend Stück, zwei Prozent und acht Euro.")
        self.assertEqual(sprechen[1], "Vom fünfzehnten bis siebenundzwanzigsten Dezember: u d m gleich vierzehn bei Dack Punkt ei ei.")
        woerter = [(i, i + 0.5, w) for i, w in enumerate(" ".join(sprechen).split())]
        anzeige = ton.zurueck(woerter, zeilen, anzahl)
        self.assertEqual([w for _, _, w in anzeige], " ".join(zeilen).split())
        with self.assertRaises(RuntimeError):
            ton.zurueck(woerter[1:], zeilen, anzahl)

    def test_abstand_wird_gemischt_und_gemessen(self):
        voice = ton_datei(self.tmp / "v.wav", [(2.0, True), (1.0, False), (2.0, True)])
        musik = ton_datei(self.tmp / "m.wav", [(3.0, True)], freq=440, amp=0.8)
        knall = ton_datei(self.tmp / "s.wav", [(0.3, True)], freq=90, amp=1.0)
        woerter = [(0.0, 2.0, "a"), (3.0, 5.0, "b")]
        werte = ton.mischen(self.tmp, voice, woerter, musik, [(0.0, knall, 1.0)], 6.2)
        self.assertGreaterEqual(werte["abstand"], 20)
        ton.pruefen(werte)
        bett = ton.lesen(self.tmp / "ton_bett.wav")
        pegel = lambda a, b: np.sqrt(np.mean(bett[int(a * ton.SR):int(b * ton.SR)] ** 2))
        self.assertGreater(pegel(2.45, 2.55), 1.5 * pegel(1.0, 1.5))   # in der Pause hoeher
        self.assertLess(pegel(6.1, 6.2), 0.2 * pegel(1.0, 1.5))        # Ausklang
        self.assertAlmostEqual(len(bett) / ton.SR, 6.2, delta=0.01)

    def test_unter_16_db_ist_hart(self):
        stimme = ton.lesen(ton_datei(self.tmp / "v.wav", [(3.0, True)]))
        woerter = [(0.0, 3.0, "a")]
        self.assertAlmostEqual(ton.abstand(stimme, stimme * 10 ** (-12 / 20), woerter), 12, delta=0.5)
        with self.assertRaises(kritiker_check.HarteSperre):
            ton.pruefen({"abstand": 15.9})
        ton.pruefen({"abstand": 16.0})


if __name__ == "__main__":
    unittest.main()
