"""Transport und Modellwechsel mit virtueller Uhr, ohne echte Anfragen."""
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if not getattr(sys, "offline_guard", False):
    raise RuntimeError("Nur mit tools/gf_offline.py q28_budget ausführen")

from test_s2_llm_budget import auto, Uhr


def antwort(text, modell=None):
    daten = {"model": modell, "choices": [{"message": {"content": text}}]}
    return io.BytesIO(json.dumps(daten).encode())


class Budget(unittest.TestCase):
    def setUp(self):
        self.assertEqual(Path(auto.__file__).resolve(), Path.cwd() / "gf/auto.py")
        self.uhr = Uhr()
        self.start = self.uhr.time()
        self.wege = []
        self.enterContext(patch.multiple(auto, time=self.uhr, _GESPERRT={}, _POLL_TOT=[False],
                                         LETZTES_MODELL=[None], GENUTZTE_MODELLE=set()))
        self.enterContext(patch.dict(os.environ, GF_FLASH_LITE_BEREIT="0"))
        self.key = self.enterContext(patch.object(auto, "env_key", return_value="test"))
        self.http = self.enterContext(patch("urllib.request.urlopen", side_effect=self.anfrage))

    def anfrage(self, req, timeout):
        modell = json.loads(req.data)["model"]
        self.wege.append((modell, self.uhr.time() - self.start, timeout))
        return self.verhalten(modell, timeout)

    @property
    def modelle(self):
        return [weg[0] for weg in self.wege]

    def test_identitaet_nur_bei_bekanntem_modell(self):
        for alias, gemeldet, soll in [
                ("auto", None, None), ("auto:smart", "  ", None), ("auto", {}, None),
                ("auto", "auto:smart", None), ("auto", " konkret ", "konkret"),
                ("direkt", None, "direkt")]:
            with self.subTest(alias=alias, gemeldet=gemeldet):
                self.verhalten = lambda m, t: antwort("Text", gemeldet)
                self.assertEqual(auto.llm("Test", model=alias), "Text")
                self.assertEqual(auto.LETZTES_MODELL[0], soll)

    def test_leere_und_defekte_antwort_wechseln_sofort_die_route(self):
        for defekt in (antwort(None), antwort("   "), antwort(24), io.BytesIO(b"kein JSON"),
                       io.BytesIO(b'{"choices":[]}')):
            with self.subTest(defekt=defekt):
                self.wege.clear()
                self.verhalten = lambda m, t: defekt if len(self.wege) == 1 else antwort("gut", "zweites")
                self.assertEqual(auto.llm("Test"), "gut")
                self.assertEqual(self.modelle, ["auto", "auto:smart"])
                self.assertEqual(self.wege[-1][1], 0)

    def test_ungueltiger_rollentext_dann_json(self):
        with patch.object(auto.team, "ROLLEN_LOG", []):
            self.verhalten = lambda m, t: antwort("kein JSON" if m == "auto" else '{"ok": true}', "Testmodell")
            self.assertEqual(auto.team.ruf("Test", "Test", "ai-tricks", {}, mit_skills=False), {"ok": True})
            self.assertEqual(self.modelle, ["auto", "auto:smart"])

    def test_sperre_eines_nim_modells_sperrt_nicht_beide(self):
        self.key.side_effect = lambda name: "test" if name == "NVIDIA_API_KEY" else None
        self.verhalten = lambda m, t: antwort("ok", m)
        auto._GESPERRT[auto.NVIDIA_TEXT_MODELL] = self.start + 60
        self.assertEqual(auto.llm("Test", nur_gemini=True), "ok")
        self.assertEqual(self.modelle, [auto.NVIDIA_KRITIK])
        self.assertEqual(auto.LETZTES_MODELL[0], auto.NVIDIA_KRITIK)

    def test_kein_aufruf_unter_mindestrest(self):
        with patch.object(auto, "LLM_BUDGET_S", 7.999):
            with self.assertRaisesRegex(RuntimeError, "Zeitbudget"):
                auto.llm("Test")
        with self.assertRaisesRegex(RuntimeError, "Zeitbudget"):
            auto._llm_lauf("Test", budget=0)
        self.http.assert_not_called()

    def test_verspaetete_antwort_und_letzte_zulaessige(self):
        self.key.side_effect = lambda name: "test" if name == "FREELLMAPI_KEY" else None
        with patch.object(auto, "LLM_BUDGET_S", 10):
            for sek in (9.99, 10.1):
                self.wege.clear()
                self.verhalten = lambda m, t: self.uhr.sleep(sek) or antwort("ok", m)
                if sek < 10:
                    self.assertEqual(auto.llm("Test"), "ok")
                else:
                    with self.assertRaisesRegex(RuntimeError, "Zeitbudget"):
                        auto.llm("Test")
                self.assertEqual(self.modelle, ["auto"])

    def ausfall(self, m, timeout):
        if m == auto.GEMINI_TEXT_MODELL:
            raise RuntimeError("HTTP Error 429")
        self.uhr.sleep(timeout)
        raise TimeoutError("timed out")

    @patch.dict(os.environ, GF_FLASH_LITE_BEREIT="1")
    def test_reserve_ist_keine_gemessene_wartezeit(self):
        self.verhalten = self.ausfall
        with self.assertRaises(RuntimeError) as fehler:
            auto.llm("Test", model="start")
        self.assertEqual(self.modelle, ["start", "gemini-3.5-flash-lite", "auto:smart",
                                       "auto", auto.GEMINI_TEXT_MODELL,
                                       auto.NVIDIA_TEXT_MODELL, auto.NVIDIA_KRITIK])
        self.assertEqual(self.wege[3][2], 25)
        self.assertEqual(self.wege[4][1], 250)
        self.assertEqual(self.uhr.time() - self.start, 400)
        for wert in ("420 s", "170 s", "429", auto.NVIDIA_TEXT_MODELL, auto.NVIDIA_KRITIK, "400 s", "20 s"):
            self.assertIn(wert, str(fehler.exception))

    def limit(self, m, timeout):
        if self.uhr.time() >= self.start + 60:
            return antwort("wieder frei", m)
        raise RuntimeError("HTTP Error 402" if m == "openai" else "HTTP Error 429")

    def test_zweiter_durchgang_hat_eigenen_reserveanteil(self):
        self.verhalten = self.limit
        with patch.object(auto, "LLM_BUDGET_S", 110):
            self.assertEqual(auto.llm("Test"), "wieder frei")
        self.assertEqual(self.wege[-1], ("auto", 60, 25))
        self.assertEqual(self.modelle.count("openai"), 1)

    def test_ueberzogene_pause_laesst_keinen_neuen_aufruf_zu(self):
        self.verhalten = self.limit
        self.uhr.sleep = lambda s: setattr(self.uhr, "t", self.uhr.t + s + 51)
        with patch.object(auto, "LLM_BUDGET_S", 110):
            with self.assertRaisesRegex(RuntimeError, "Zeitbudget"):
                auto.llm("Test")
        self.assertEqual(self.uhr.time() - self.start, 111)
        self.assertFalse(any(start >= 60 for _, start, _ in self.wege))

    @patch.dict(os.environ, GF_FLASH_LITE_BEREIT="1")
    def test_erfolg_bei_419_99_und_ausfall_bei_420(self):
        def antworten(m, timeout):
            if m == auto.GEMINI_TEXT_MODELL:
                self.uhr.sleep(20)
            if m == auto.NVIDIA_KRITIK and knapp:
                self.uhr.sleep(timeout - 0.01)
                return antwort("zulässig", m)
            return self.ausfall(m, timeout)

        self.verhalten = antworten
        for knapp in (True, False):
            auto._GESPERRT.clear()  # Zwei unabhängige Läufe, keine Sperrzeiten aus der ersten Probe.
            self.wege.clear()
            anfang = self.uhr.time()
            if knapp:
                self.assertEqual(auto.llm("Test", model="start"), "zulässig")
            else:
                with self.assertRaisesRegex(RuntimeError, "0 s Rest"):
                    auto.llm("Test", model="start")
            self.assertAlmostEqual(self.uhr.time() - anfang, 419.99 if knapp else 420)
            self.assertEqual(len(self.wege), 7)
            self.assertTrue(all(8 <= t <= 75 for _, _, t in self.wege))

    def test_ablehnung_keine_identische_wiederholung(self):
        def abgelehnt(m, timeout):
            if m == "auto":
                raise RuntimeError(f"HTTP Error {code}")
            return antwort("ok", "zweites")

        self.verhalten = abgelehnt
        for code in (400, 401, 402, 403, 404):
            with self.subTest(code=code):
                self.wege.clear()
                self.assertEqual(auto.llm("Test"), "ok")
                self.assertEqual(self.modelle, ["auto", "auto:smart"])

    def test_dienstfehler_bleibt_ohne_fremdtext(self):
        self.key.return_value = None
        self.http.side_effect = RuntimeError("HTTP Error 402: Details der synthetischen Anfrage")
        with patch("sys.stdout", new=io.StringIO()) as ausgabe, self.assertRaisesRegex(RuntimeError, "402") as fehler:
            auto.llm("Test")
        self.assertNotIn("synthetischen", str(fehler.exception) + ausgabe.getvalue())
        self.http.assert_called_once()
