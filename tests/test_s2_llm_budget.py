"""S2 13.12.: auto.llm() mit simulierter Uhr - Restbudget, Timeout, 429, 413, Rueckfall.
Reproduktion der Codex-Abnahme am alten Stand:  py -B tests/test_s2_llm_budget.py --alt <pfad/zu/altem/auto.py>
(alter Stand: origin/main c97ccf5 -> 492 s bei 420 s Budget, 7 identische 413-Versuche)."""
import importlib.util
import io
import os
import pathlib
import sys
import types
import unittest
import urllib.error

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
GF = pathlib.Path(__file__).resolve().parents[1] / "gf"
sys.path.insert(0, str(GF))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)
sys.stdout.reconfigure(encoding="utf-8")

import auto  # noqa: E402

PROMPT = ("FACT SHEET:\n- Fakt eins (Beleg: \"Satz aus der Quelle\")\nHOOK EVIDENCE:\n- \"Beleg\"\n"
          "<<QUELLTEXT>>" + "roher Artikeltext " * 400 + "<</QUELLTEXT>>\nWrite the script.")


class Uhr:
    def __init__(self):
        self.t = 1000.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += max(s, 0)


def simuliere(modul, verhalten, model="auto", key=True, budget=420, gesperrt=None):
    """Fuehrt modul.llm() mit simulierter Zeit aus. verhalten(url, model, prompt, timeout, uhr) -> Antwort oder Exception.
    Liefert dict: ergebnis/fehler, dauer, anfragen [(start, ende, url, model, prompt_len)]."""
    uhr, anfragen = Uhr(), []
    t0 = uhr.t

    def fake_chat(url, prompt, headers, mod, system=None, timeout=75):
        start = uhr.t - t0
        try:
            return verhalten(url, mod, prompt, timeout, uhr)
        finally:
            anfragen.append((round(start, 1), round(uhr.t - t0, 1), "freellm" if "pollinations" not in url else "poll",
                             mod, len(prompt) + len(system or "")))

    alt = (modul._chat, modul.time, modul.env_key, modul.LLM_BUDGET_S, dict(modul._GESPERRT))
    if hasattr(modul, "_POLL_TOT"):
        modul._POLL_TOT[0] = False
    modul._chat = fake_chat
    modul.time = types.SimpleNamespace(time=uhr.time, sleep=uhr.sleep)
    modul.env_key = (lambda n: "k") if key else (lambda n: None)
    modul.LLM_BUDGET_S = budget
    modul._GESPERRT.clear()
    modul._GESPERRT.update(gesperrt or {})
    raus = {"anfragen": anfragen}
    stdout, sys.stdout = sys.stdout, io.StringIO()
    try:
        raus["ergebnis"] = modul.llm(PROMPT, model=model)
    except Exception as e:
        raus["fehler"] = e
    finally:
        sys.stdout = stdout
        modul._chat, modul.time, modul.env_key, modul.LLM_BUDGET_S = alt[:4]
        modul._GESPERRT.clear(); modul._GESPERRT.update(alt[4])
    raus["dauer"] = round(uhr.t - t0, 1)
    return raus


def timeout_immer(url, mod, prompt, timeout, uhr):
    uhr.sleep(min(timeout, 75))
    raise TimeoutError("timed out")


def http(code, dauer=0.5):
    def f(url, mod, prompt, timeout, uhr):
        uhr.sleep(dauer)
        raise urllib.error.HTTPError(url, code, {413: "Payload Too Large", 429: "Too Many Requests"}.get(code, "x"), {}, None)
    return f


class LLMBudgetTest(unittest.TestCase):
    def test_standard_timeout_bleibt_im_budget(self):
        r = simuliere(auto, timeout_immer)
        self.assertIn("fehler", r)
        self.assertLessEqual(r["dauer"], 420)
        self.assertTrue(all(e <= 420 for _, e, *_ in r["anfragen"]))

    def test_explizites_modell_492s_fall_bleibt_im_budget(self):
        r = simuliere(auto, timeout_immer, model="gpt-oss-120b")
        self.assertIn("fehler", r)
        self.assertIn("Zeitbudget", str(r["fehler"]))
        self.assertLessEqual(r["dauer"], 420)
        # jede Anfrage endet vor dem Budget, kein Modell wird nach einem Timeout gleich nochmal gefragt
        modelle = [a[3] for a in r["anfragen"] if a[2] == "freellm"]
        self.assertEqual(len(modelle), len(set(modelle)), modelle)

    def test_413_kein_identischer_wiederholungsversuch(self):
        r = simuliere(auto, http(413), key=False)
        self.assertIsInstance(r["fehler"], auto.LLMZuGross)
        self.assertIn("413", str(r["fehler"]))
        laengen = [a[4] for a in r["anfragen"]]
        self.assertEqual(len(laengen), 2, r["anfragen"])          # Original + einmal gekuerzt, dann Schluss
        self.assertLess(laengen[1], laengen[0])
        self.assertLess(r["dauer"], 5)

    def test_413_gekuerzt_erfolgreich_mit_faktenblatt(self):
        gesehen = []

        def v(url, mod, prompt, timeout, uhr):
            gesehen.append(prompt)
            if "<<QUELLTEXT>>" in prompt:
                raise urllib.error.HTTPError(url, 413, "Payload Too Large", {}, None)
            return "OK"
        r = simuliere(auto, v, key=False)
        self.assertEqual(r.get("ergebnis"), "OK")
        self.assertIn("FACT SHEET", gesehen[-1])
        self.assertIn("HOOK EVIDENCE", gesehen[-1])
        self.assertNotIn("roher Artikeltext", gesehen[-1])

    def test_429_naechstes_modell_sofort(self):
        def v(url, mod, prompt, timeout, uhr):
            if mod == "gpt-oss-120b":
                return http(429)(url, mod, prompt, timeout, uhr)
            return "OK von " + mod
        r = simuliere(auto, v, model="gpt-oss-120b")
        self.assertEqual(r.get("ergebnis"), "OK von auto:smart")
        self.assertEqual([a[3] for a in r["anfragen"]], ["gpt-oss-120b", "auto:smart"])
        self.assertLess(r["dauer"], 5)

    def test_timeout_dann_erfolgreicher_rueckfall_modell(self):
        def v(url, mod, prompt, timeout, uhr):
            if mod in ("auto", "auto:smart"):
                return timeout_immer(url, mod, prompt, timeout, uhr)
            return "OK " + mod
        r = simuliere(auto, v)
        self.assertEqual(r.get("ergebnis"), "OK gpt-oss-120b")
        self.assertEqual(r["dauer"], 150.0)                    # 2 x 75 s, keine Wiederholung desselben Modells

    def test_alle_freellm_timeout_dann_pollinations(self):
        def v(url, mod, prompt, timeout, uhr):
            if "pollinations" in url:
                return "OK Pollinations"
            return timeout_immer(url, mod, prompt, timeout, uhr)
        r = simuliere(auto, v)
        self.assertEqual(r.get("ergebnis"), "OK Pollinations")
        self.assertEqual(r["dauer"], 225.0)                    # auto, auto:smart, gpt-oss-120b je einmal

    def test_gesperrte_modelle_kosten_keine_zeit(self):
        r = simuliere(auto, lambda url, mod, p, t, u: "OK" if "pollinations" in url else timeout_immer(url, mod, p, t, u),
                      gesperrt={m: 10 ** 12 for m in ("auto", "auto:smart", "gpt-oss-120b")})
        self.assertEqual(r.get("ergebnis"), "OK")
        self.assertEqual([a[2] for a in r["anfragen"]], ["poll"])
        self.assertEqual(r["dauer"], 0.0)

    def test_402_pollinations_nicht_wiederholt(self):
        r = simuliere(auto, http(402), key=False)
        self.assertIn("402", str(r["fehler"]))
        self.assertEqual(len(r["anfragen"]), 1)

    def test_400_context_length_wie_413(self):
        def v(url, mod, prompt, timeout, uhr):
            raise urllib.error.HTTPError(url, 400, "Bad Request", {}, io.BytesIO(b'{"error":"maximum context length exceeded"}'))
        r = simuliere(auto, v, key=False)
        self.assertIsInstance(r["fehler"], auto.LLMZuGross)
        self.assertEqual(len(r["anfragen"]), 2)

    def test_kurz_gesperrt_wartet_statt_rueckfall(self):
        r = simuliere(auto, lambda url, mod, p, t, u: "OK " + mod if "pollinations" not in url else "POLL",
                      gesperrt={"auto": 1030, "auto:smart": 10 ** 12, "gpt-oss-120b": 10 ** 12})
        self.assertEqual(r.get("ergebnis"), "OK auto")
        self.assertEqual(r["dauer"], 30.0)

    def test_pollinations_tot_wird_nicht_erneut_gefragt(self):
        auto._POLL_TOT[0] = True
        try:
            uhr, n = Uhr(), []
            alt = (auto._chat, auto.time, auto.env_key)
            auto._chat = lambda *a, **k: n.append(1) or "x"
            auto.time = types.SimpleNamespace(time=uhr.time, sleep=uhr.sleep)
            auto.env_key = lambda k: None
            with self.assertRaisesRegex(RuntimeError, "Pollinations lehnt"):
                auto.llm("p")
            self.assertEqual(n, [])
        finally:
            auto._chat, auto.time, auto.env_key = alt
            auto._POLL_TOT[0] = False

    def test_restbudget_begrenzt_timeout(self):
        r = simuliere(auto, timeout_immer, budget=100)
        self.assertLessEqual(r["dauer"], 100)
        self.assertTrue(all(e <= 100 for _, e, *_ in r["anfragen"]))
        self.assertIn("Zeitbudget", str(r["fehler"]))


def reproduktion(pfad):
    spec = importlib.util.spec_from_file_location("auto_alt", pfad)
    alt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(alt)
    print("Reproduktion am alten Stand:", pfad)
    for name, kw in (("Standard (auto), alles Timeout", dict(verhalten=timeout_immer)),
                     ("explizites Modell gpt-oss-120b, alles Timeout", dict(verhalten=timeout_immer, model="gpt-oss-120b")),
                     ("HTTP 413 sofort (0 s), ohne FreeLLM-Key", dict(verhalten=http(413, 0), key=False))):
        r = simuliere(alt, **kw)
        gleich = [a for a in r["anfragen"] if a[2] == "poll"]
        print(f"- {name}: Ende bei {r['dauer']} s (Budget 420), Anfragen {len(r['anfragen'])}, "
              f"Pollinations-Start {gleich[0][0] if gleich else '-'} s, letzter Start {r['anfragen'][-1][0]} s, "
              f"identische Laengen {len({a[4] for a in r['anfragen']}) == 1}, Fehler: {str(r.get('fehler'))[:70]}")


if __name__ == "__main__":
    if "--alt" in sys.argv:
        reproduktion(sys.argv[sys.argv.index("--alt") + 1])
    else:
        unittest.main(verbosity=1)
