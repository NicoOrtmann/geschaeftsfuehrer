"""Gemini-Text-Rueckfall (13.12. abends, Lauf 49147926867): FreeLLMAPI 429/Timeout/502 + Pollinations 402 -> Gemini.
    py -B tests/test_llm_gemini_rueckfall.py
"""
import pathlib, sys, unittest, urllib.error, io

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "gf"))
sys.path.insert(0, str(ROOT / "tests"))
import auto  # noqa: E402
from test_s2_llm_budget import simuliere  # noqa: E402


def http(code):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b""))


def produktion_13_12(gemini):
    """FreeLLM: gpt-oss-120b 429, auto/auto:smart Timeout, Pollinations 402, Gemini nach Vorgabe."""
    def v(url, mod, prompt, timeout, uhr):
        if "generativelanguage" in url:
            return gemini(uhr)
        if "pollinations" in url:
            raise http(402)
        if mod == "gpt-oss-120b":
            raise http(429)
        uhr.sleep(min(timeout, 75))
        raise TimeoutError("timed out")
    return v


class GeminiRueckfall(unittest.TestCase):
    def test_produktionsfall_wird_von_gemini_gerettet(self):
        r = simuliere(auto, produktion_13_12(lambda uhr: "OK von Gemini"))
        self.assertEqual(r.get("ergebnis"), "OK von Gemini", r.get("fehler"))
        self.assertLessEqual(r["dauer"], 420)
        self.assertEqual([a[3] for a in r["anfragen"]][-1], auto.GEMINI_TEXT_MODELL)
        self.assertIn(auto.GEMINI_TEXT_MODELL, auto.GENUTZTE_MODELLE)

    def test_pollinations_502_laesst_gemini_restzeit(self):
        """Review: FreeLLM 429, Pollinations 502 bei jedem Versuch -> Gemini bekommt noch eine volle Anfrage."""
        def v(url, mod, prompt, timeout, uhr):
            if "generativelanguage" in url:
                self.assertGreaterEqual(timeout, 60, "Gemini braucht echte Restzeit")
                return "OK von Gemini"
            if "pollinations" in url:
                uhr.sleep(min(timeout, 20))
                raise http(502)
            raise http(429)
        r = simuliere(auto, v)
        self.assertEqual(r.get("ergebnis"), "OK von Gemini", r.get("fehler"))
        self.assertLessEqual(r["dauer"], 420)

    def test_gemini_429_liefert_klaren_fehler(self):
        def g(uhr):
            raise http(429)
        r = simuliere(auto, produktion_13_12(g))
        self.assertIn("Gemini", str(r.get("fehler")))
        # Waechter 21.12.: innerhalb eines Durchgangs kein 429-Wiederholen; llm() startet nach 60 s Pause hoechstens
        # einen zweiten Durchgang im Restbudget -> hoechstens 1 Gemini-Anfrage je Durchgang, Gesamtdauer <= Budget
        gem = [a for a in r["anfragen"] if a[3] == auto.GEMINI_TEXT_MODELL]
        self.assertLessEqual(len(gem), 2, "429 nicht wiederholen")
        if len(gem) == 2:
            self.assertGreaterEqual(gem[1][0] - gem[0][0], 60, "zweiter Durchgang erst nach Pause")
        self.assertLessEqual(r["dauer"], auto.LLM_BUDGET_S)

    def test_ohne_gemini_key_alter_fehler(self):
        alt = auto.env_key
        r = simuliere(auto, produktion_13_12(lambda uhr: "nie"))
        self.assertEqual(r.get("ergebnis"), "nie")   # mit Key
        auto_env = auto.env_key
        try:
            import types  # noqa: F401
            r = simuliere(auto, produktion_13_12(lambda uhr: "nie"), key=False)
        finally:
            auto.env_key = alt
        self.assertIn("LLM nicht erreichbar", str(r.get("fehler")))
        self.assertFalse(any(a[3] == auto.GEMINI_TEXT_MODELL for a in r["anfragen"]))

    def test_autor_modell_unterscheidet_sich_vom_kritiker(self):
        import kritiker_video
        self.assertNotEqual(auto.GEMINI_TEXT_MODELL, "gemini-flash-lite-latest")
        import inspect
        self.assertIn("gemini-flash-lite-latest", inspect.getsource(kritiker_video._gemini))


if __name__ == "__main__":
    unittest.main(verbosity=1)
