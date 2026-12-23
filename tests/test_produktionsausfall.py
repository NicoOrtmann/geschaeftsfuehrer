import io
import json
import os
import unittest
from unittest.mock import patch

from test_s2_llm_budget import auto, http, simuliere, timeout_immer


LITE = "gemini-3.5-flash-lite"


def ausfall(url, mod, prompt, timeout, uhr):
    if mod == LITE:
        return "Antwort"
    if mod in ("gpt-oss-120b", auto.GEMINI_TEXT_MODELL):
        return http(429)(url, mod, prompt, timeout, uhr)
    if "pollinations" in url:
        return http(402)(url, mod, prompt, timeout, uhr)
    return timeout_immer(url, mod, prompt, timeout, uhr)


class Produktionsausfall(unittest.TestCase):
    def test_autor_alias_wird_bei_kritik_uebersprungen(self):
        import kritiker_video
        antwort = {"model": LITE, "choices": [{"message": {"content": "Text"}}]}
        kritik = {"candidates": [{"content": {"parts": [{"text": "Urteil"}]}}]}
        with patch.object(auto, "GENUTZTE_MODELLE", set()), patch.object(auto, "env_key", return_value="test"), \
                patch("urllib.request.urlopen", side_effect=[
                    io.BytesIO(json.dumps(antwort).encode()), io.BytesIO(json.dumps(kritik).encode())
                ]) as abruf:
            auto._chat(auto.FREELLM_URL, "Probe", {}, LITE)
            self.assertEqual(kritiker_video._gemini("Test", ""), "Urteil")
            self.assertIn("/gemini-flash-latest:", abruf.call_args.args[0].full_url)

    @patch.dict(os.environ, GF_FLASH_LITE_BEREIT="1")
    def test_ausfall_beider_kanaele(self):
        for start in ("auto", "auto:smart", "gpt-oss-120b"):
            with self.subTest(start=start):
                r = simuliere(auto, ausfall, model=start)
                self.assertEqual(r.get("ergebnis"), "Antwort", r.get("fehler"))
                self.assertEqual([a[3] for a in r["anfragen"]], [start, LITE])
                self.assertLessEqual(r["dauer"], 75)

    @patch.dict(os.environ, GF_FLASH_LITE_BEREIT="0")
    def test_ohne_startbestaetigung(self):
        r = simuliere(auto, ausfall)
        self.assertIn("fehler", r)
        self.assertNotIn(LITE, [a[3] for a in r["anfragen"]])
        self.assertLessEqual(r["dauer"], 420)

    @patch.dict(os.environ, GF_FLASH_LITE_BEREIT="1")
    def test_sperre_gilt_auch_fuer_ersatz(self):
        r = simuliere(auto, ausfall, gesperrt={LITE: 10**12})
        self.assertNotIn(LITE, [a[3] for a in r["anfragen"]])
        self.assertLessEqual(r["dauer"], 420)
