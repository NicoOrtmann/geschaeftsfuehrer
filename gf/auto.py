"""Auto-Shorts: freies LLM -> Skript -> Edge-TTS (Wortzeiten) -> ASS-Untertitel -> ffmpeg -> QC.
Posten passiert NIE hier. Ausgabe: out/<nische>/<datum>_<slug>/ mit video.mp4, caption.txt, script.json, qc.json, REVIEW.md
Aufruf: py -3.12 auto.py run [--je 3] [--nische ai-tricks]   |   py -3.12 auto.py qc <ordner>
"""
import asyncio, json, re, subprocess, sys, datetime, pathlib, urllib.request, time
import edge_tts
import gehirn
import bilder
import team

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
SUB_FONT = __import__('os').environ.get('SUB_FONT', 'Arial Black')
OUT = ROOT / "out"
STATE = ROOT / "state.json"
NICHEN = json.loads((ROOT / "nischen.json").read_text(encoding="utf-8"))
LLM_URL = "https://text.pollinations.ai/openai"   # frei, ohne Key (Stand 07.12.2026 getestet; 16.12.: nur noch 400)
POLL_GEN_URL = "https://gen.pollinations.ai/v1/chat/completions"   # mit POLLINATIONS_TOKEN (wie kritiker_video)


import os
FREELLM_URL = os.environ.get("FREELLM_URL", "http://127.0.0.1:31415/v1/chat/completions")   # FreeLLMAPI Desktop-App (lokal)
FREELLM_EXE = os.environ.get("FREELLM_EXE") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "freellmapi-desktop",
                                                            "FreeLLMAPI.exe")
LLM_BUDGET_S = 420   # 12.12.: ein llm()-Aufruf darf hoechstens so lange dauern (vorher bis ~20 Min. im Pollinations-Rueckfall)


def _freellm_antwortet(timeout=5):
    """Antwortet der lokale Server ueberhaupt (auch 401/404 = Server laeuft)?"""
    import urllib.error
    try:
        urllib.request.urlopen(FREELLM_URL.split("/v1/")[0] + "/", timeout=timeout)
        return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def freellm_bereit(warten=30, starten=True):
    """Nico 12.12.: vor jedem Lauf pruefen, ob FreeLLMAPI antwortet. Wenn nicht: einmal starten, bis `warten` s warten,
    sonst RuntimeError mit klarer Meldung (statt stundenlang im Rueckfall zu haengen). Nur lokal; Cloud nutzt keinen lokalen Server."""
    lokal = any(h in FREELLM_URL for h in ("127.0.0.1", "localhost"))
    if not lokal or os.environ.get("GITHUB_ACTIONS") == "true" or not env_key("FREELLMAPI_KEY"):
        return True
    if _freellm_antwortet():
        return True
    if not (starten and os.path.exists(FREELLM_EXE)):
        raise RuntimeError(f"FreeLLMAPI antwortet nicht ({FREELLM_URL.split('/v1/')[0]}) und Programm nicht gefunden (FREELLM_EXE)")
    print(f"FreeLLMAPI antwortet nicht -> starte {FREELLM_EXE}, warte bis {warten} s")
    subprocess.Popen([FREELLM_EXE], creationflags=getattr(subprocess, "DETACHED_PROCESS", 0), close_fds=True)
    ende = time.time() + warten
    while time.time() < ende:
        time.sleep(2)
        if _freellm_antwortet():
            print("FreeLLMAPI antwortet wieder")
            return True
    raise RuntimeError(f"FreeLLMAPI antwortet nicht: einmal gestartet, nach {warten} s keine Antwort -> Lauf abgebrochen")


def env_key(name):
    import os
    k = os.environ.get(name)
    if not k and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = winreg.QueryValueEx(h, name)[0]
        except OSError:
            k = None
    return k


class LLMAntwortFehler(RuntimeError):
    """Unbrauchbare Antwort des Endpunkts. Direkt zur nächsten zulässigen Route."""


def _chat(url, prompt, headers, model, system=None, timeout=75):
    LETZTES_MODELL[0] = None
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
    body = json.dumps({"model": model, "temperature": 0.9, "messages": msgs}).encode()
    req = urllib.request.Request(url, body, {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            j = json.load(r)
        inhalt = j["choices"][0]["message"]["content"]
    except (ValueError, KeyError, TypeError, IndexError) as e:
        raise LLMAntwortFehler("ungueltiges Antwortformat") from e
    if not isinstance(inhalt, str) or not inhalt.strip():
        raise LLMAntwortFehler("leere oder ungueltige Textantwort")
    # Waechter 19.12.: Pollinations-Gen-Endpunkt meldet leeres Guthaben mit HTTP 200 + Text ("more than your balance")
    # -> galt als Antwort, alle Rollen "kein JSON" (17./18.12. 0 Posts). Als 402 werten -> Pollinations aus, Gemini.
    if "more than your balance" in inhalt[:300].lower() or "enter.pollinations.ai/quests" in inhalt[:400]:
        raise RuntimeError("HTTP Error 402: Pollinations-Guthaben leer (Antwort mit Status 200)")
    # Ein Routername belegt keine Identität. Feste Modelle bleiben zuordenbar.
    name = j.get("model")
    name = (name.strip() if isinstance(name, str) else "") or model
    if name.lower().split(":")[0] != "auto":
        LETZTES_MODELL[0] = name
    GENUTZTE_MODELLE.add(name)
    if name == "gemini-3.5-flash-lite":
        GENUTZTE_MODELLE.add("gemini-flash-lite-latest")
    return inhalt


LETZTES_MODELL = [None]
GENUTZTE_MODELLE = set()   # alle Text-Modelle, die am aktuellen Video geschrieben haben (team._bauen setzt zurueck)


_GESPERRT = {}
GEMINI_TEXT_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
GEMINI_TEXT_MODELL = os.environ.get("GF_GEMINI_TEXT_MODELL", "gemini-flash-latest")
if GEMINI_TEXT_MODELL == "gemini-flash-lite-latest":   # Primaermodell des Video-Kritikers -> Autor waere = Kritiker
    GEMINI_TEXT_MODELL = "gemini-flash-latest"
NVIDIA_TEXT_URL = "https://integrate.api.nvidia.com/v1/chat/completions"   # NIM, OpenAI-kompatibel, Gratis-Developer-Key
NVIDIA_TEXT_MODELL = os.environ.get("GF_NVIDIA_TEXT_MODELL", "qwen/qwen4-35b-a3b")
NVIDIA_KRITIK = os.environ.get("GF_NVIDIA_KRITIK", "nvidia/nemotron-3.5-lightning-30b-a3b")  # gemma-3-12b-it: 404 am 19.12.
GEMINI_RESERVE_S = 90      # Review 13.12.: haengt Pollinations (502/Timeout), bleibt diese Restzeit fuer den Gemini-Rueckfall
MIN_ANFRAGE_S = 8          # S2 13.12.: unter dieser Restzeit keine neue Anfrage mehr starten
SPERRE_TIMEOUT_S = 300     # Modell, das in den Timeout lief, 5 Min. ueberspringen (lokal 13.12.: "auto" hing zeitweise 75 s)
SPERRE_429_S = 60          # Entwurf 13.12.: Gratis-Limits erholen sich meist binnen einer Minute
MAX_WARTEN_S = 60          # sind alle Modelle gesperrt: so lange hoechstens auf das zuerst frei werdende warten
_POLL_TOT = [False]        # Pollinations hat 401/402/403 geantwortet -> fuer diesen Prozess nicht mehr fragen
# S2 13.12.: lokal antwortete "gpt-oss-120b" in 0,3 s, "auto"/"auto:smart" liefen in 75-s-Timeouts -> ausdrueckliches Modell
# als letzter FreeLLMAPI-Versuch vor Pollinations (Router-Einstellungen in FreeLLMAPI selbst bleiben unberuehrt)
RUECKFALL_MODELL = os.environ.get("GF_RUECKFALL_MODELL", "gpt-oss-120b")


class LLMZuGross(RuntimeError):
    """HTTP 413: der unveraenderte Request ist zu gross. Nie identisch wiederholen (Codex 13.12.: 7x derselbe 413)."""


def _http_code(e):
    c = getattr(e, "code", None)
    if isinstance(c, int):
        return c
    m = re.search(r"HTTP Error (\d{3})", str(e))
    return int(m.group(1)) if m else None


def _zu_gross(e):
    """413 oder ein 400/500, dessen Text 'zu gross / context length' meldet (Review 13.12.: manche Router melden so)."""
    code = _http_code(e)
    if code == 413:
        return True
    if code in (400, 422, 500):
        try:
            text = e.read().decode(errors="replace")[:400].lower() if hasattr(e, "read") else ""
        except Exception:
            text = ""
        return any(w in text + str(e).lower() for w in ("context length", "too large", "too long", "maximum context", "token limit"))
    return False


def _ist_timeout(e):
    return isinstance(e, TimeoutError) or "timed out" in str(e).lower() or "timeout" in type(e).__name__.lower()


def _fehlerart(e):
    """Keine Antworttexte, URLs oder Anfragedaten in den Produktionsbericht übernehmen."""
    code = _http_code(e)
    if code:
        return f"HTTP Error {code}"
    if _ist_timeout(e):
        return "timed out"
    return str(e) if isinstance(e, LLMAntwortFehler) else type(e).__name__


def kurz_system(system, je=900):
    """Kuerzt den System-Prompt (Skills, Vorbilder, Zahlen) je Abschnitt; Regeln und Kopf bleiben vorne erhalten."""
    if not system:
        return system
    teile = system.split("\n\n### ")
    # Review 13.12.: gelernte Regeln ("highest priority") bleiben ganz
    return "\n\n### ".join([teile[0][:1500]] + [t if t.startswith("YOUR OWN LEARNED RULES") else t[:je] for t in teile[1:]])


def ohne_quelltext(prompt):
    """Entfernt den rohen Quelltext (<<QUELLTEXT>> ... <</QUELLTEXT>>). Faktenblatt und Belegstellen stehen davor und bleiben."""
    return re.sub(r"<<QUELLTEXT>>.*?<</QUELLTEXT>>", "(raw source text omitted: request too large; use ONLY the fact sheet "
                  "and the quoted evidence above)", prompt, flags=re.S)


def standard_kuerzen(prompt, system):
    return ohne_quelltext(prompt), kurz_system(system)


def llm(prompt, versuche=7, system=None, model="auto", kuerzen=standard_kuerzen, nur_gemini=False, kritik=False):
    """Waechter 21.12.: 0 Posts, 5 von 9 Slots am selben Tag an "LLM nicht erreichbar" (FreeLLMAPI/Gemini 429,
    Pollinations 402, NVIDIA Timeout gleichzeitig). Gratis-Limits erholen sich meist binnen einer Minute ->
    scheitert die ganze Kette schnell an 429/Timeouts, einmal 60 s warten und die Kette im RESTbudget neu starten
    (dieselbe Frist gilt fuer beide Durchgaenge, eine verspaetete Antwort wird verworfen)."""
    t0 = time.time()
    ende = t0 + LLM_BUDGET_S
    for runde in (1, 2):
        try:
            txt = _llm_lauf(prompt, versuche, system, model, kuerzen, nur_gemini, kritik, ende=ende)
            # Der Socket-Timeout begrenzt keine gesamte Antwort aus mehreren Lesevorgängen.
            if time.time() > ende:
                raise RuntimeError(f"LLM nicht erreichbar (Zeitbudget {LLM_BUDGET_S} s, Antwort zu spaet)")
            return txt
        except LLMZuGross:
            raise
        except RuntimeError as e:
            s = str(e)
            jetzt = time.time()
            rest = ende - jetzt
            if (runde == 2 or "LLM nicht erreichbar" not in s or "Zeitbudget" in s
                    or not ("429" in s or "timed out" in s.lower()) or rest < 60 + MIN_ANFRAGE_S + 30):
                raise RuntimeError(f"{s} (Runde {runde}, {jetzt - t0:.0f} s vergangen, {max(0, rest):.0f} s Rest)") from None
            print(f"  LLM-Kette komplett dicht -> 60 s Pause, dann zweiter Durchgang ({rest - 60:.0f} s geplant)")
            time.sleep(60)


def _llm_lauf(prompt, versuche=7, system=None, model="auto", kuerzen=standard_kuerzen, nur_gemini=False, kritik=False,
              budget=None, *, ende=None):
    """1. FreeLLMAPI (lokal/Cloud-Docker, Key FREELLMAPI_KEY)  2. Rueckfall Pollinations ohne Key.
    S2 13.12. (Codex-Abnahme: 492 s bei 420 s Budget, 7 identische 413-Versuche):
    - jede Anfrage bekommt hoechstens die Restzeit als Timeout, Pausen werden auf die Restzeit gekappt,
      unter MIN_ANFRAGE_S Rest startet keine neue Anfrage
    - Timeout/429 -> dieses Modell fuer diesen Lauf eine Weile ueberspringen, sofort naechstes Modell
    - 413 -> nie derselbe Request nochmal: einmal gekuerzt (Quelltext weg, Faktenblatt + Belege bleiben), sonst Abbruch
      mit Ursache (LLMZuGross)."""
    if ende is None:
        ende = time.time() + (budget if budget is not None else LLM_BUDGET_S)
    ursache = []

    def rest():
        return ende - time.time()

    def abbruch():
        raise RuntimeError(f"LLM nicht erreichbar (Zeitbudget {LLM_BUDGET_S} s erschoepft; zuletzt: {ursache[-1] if ursache else '-'})")

    budget = rest()
    if budget < MIN_ANFRAGE_S:
        abbruch()

    def pause(sek):
        if rest() - sek < MIN_ANFRAGE_S:
            abbruch()
        time.sleep(sek)

    gekuerzt = [False]
    p_s = [prompt, system]

    def bei_413(wo):
        ursache.append(f"{wo}: HTTP 413 (Prompt {len(p_s[0])} + System {len(p_s[1] or '')} Zeichen)")
        if gekuerzt[0] or not kuerzen:
            return False
        neu_p, neu_s = kuerzen(p_s[0], p_s[1])
        if (neu_p, neu_s) == (p_s[0], p_s[1]):
            return False
        gekuerzt[0] = True
        print(f"  {wo}: HTTP 413 -> gekuerzt {len(p_s[0]) + len(p_s[1] or '')} -> {len(neu_p) + len(neu_s or '')} Zeichen")
        p_s[0], p_s[1] = neu_p, neu_s
        return True

    def gemini_rueckfall(grund):
        """Gemini, danach (Waechter 19.12.) NVIDIA NIM mit dem vorhandenen Gratis-Key (bisher nur fuer Bilder genutzt):
        am 18./19.12. waren FreeLLMAPI (429/Timeout), Pollinations (kein Guthaben) und Gemini (429) gleichzeitig dicht."""
        try:
            return _nur_gemini(grund)
        except RuntimeError as e:
            nk = env_key("NVIDIA_API_KEY")
            if not nk:
                raise
            modelle = (NVIDIA_KRITIK, NVIDIA_TEXT_MODELL) if kritik else (NVIDIA_TEXT_MODELL, NVIDIA_KRITIK)
            fehler = []
            for nim in dict.fromkeys(modelle):
                if _GESPERRT.get(nim, 0) > time.time():
                    continue
                verfuegbar = rest()
                if verfuegbar < MIN_ANFRAGE_S:
                    break
                try:
                    txt = _chat(NVIDIA_TEXT_URL, p_s[0], {"Authorization": "Bearer " + nk}, nim, p_s[1],
                                timeout=min(75, verfuegbar))
                    GENUTZTE_MODELLE.add(nim)
                    print(f"  NVIDIA {nim} antwortet (Rueckfall nach Gemini)")
                    return txt
                except Exception as e2:
                    fehler.append(f"{nim}: {_fehlerart(e2)}")
                    print(f"  NVIDIA {fehler[-1]}")
                    if _http_code(e2) in (404, 410, 429) or _ist_timeout(e2):
                        _GESPERRT[nim] = time.time() + SPERRE_429_S
            if not fehler:
                raise
            raise RuntimeError(f"{e}; NVIDIA: {', '.join(fehler)}") from e

    def _nur_gemini(grund):
        """13.12. abends (Lauf 49147926867): FreeLLMAPI gpt-oss-120b 429, auto/auto:smart Timeout/502, Pollinations 402 ->
        alle Gratis-Wege dicht. Letzter Rueckfall: vorhandener Gratis-Gemini-Key (OpenAI-kompatibler Endpunkt). Modell
        bewusst 'gemini-flash-latest', der Video-Kritiker nutzt zuerst 'flash-lite' -> Kritiker != Autor bleibt pruefbar."""
        gk = env_key("GEMINI_API_KEY")
        if not gk or _GESPERRT.get(GEMINI_TEXT_MODELL, 0) > time.time():
            raise RuntimeError(grund)
        for i in range(2):
            verfuegbar = rest()
            if verfuegbar < MIN_ANFRAGE_S:
                abbruch()
            try:
                txt = _chat(GEMINI_TEXT_URL, p_s[0], {"Authorization": "Bearer " + gk}, GEMINI_TEXT_MODELL, p_s[1],
                            timeout=min(75, verfuegbar))
                GENUTZTE_MODELLE.add(GEMINI_TEXT_MODELL)   # Alias merken: der Kritiker nennt sein Modell beim Alias
                return txt
            except Exception as e:
                print(f"  Gemini {GEMINI_TEXT_MODELL} Fehler {i+1}/2: {_fehlerart(e)}")
                if _zu_gross(e):
                    if bei_413(f"Gemini {GEMINI_TEXT_MODELL}"):
                        continue
                    break
                ursache.append(f"Gemini {GEMINI_TEXT_MODELL}: {_fehlerart(e)}")
                if _http_code(e) == 429 or _ist_timeout(e):
                    _GESPERRT[GEMINI_TEXT_MODELL] = time.time() + (SPERRE_429_S if _http_code(e) == 429 else SPERRE_TIMEOUT_S)
                    break
                if isinstance(e, LLMAntwortFehler) or _http_code(e) in (400, 401, 402, 403, 404):
                    break
                if i == 0:
                    pause(6)
        knapp = f" - Zeitbudget {LLM_BUDGET_S} s erschoepft" if rest() < MIN_ANFRAGE_S + 1 else ""
        raise RuntimeError(f"{grund}; {ursache[-1] if ursache else '-'}{knapp}")

    if nur_gemini:   # Waechter 19.12.: team.ruf fragt Gemini direkt, wenn alle FreeLLMAPI-Modelle kein JSON lieferten
        return gemini_rueckfall("Gemini direkt nicht verfuegbar (kein Key oder gesperrt)")
    reserve = min(GEMINI_RESERVE_S, budget / 4) if env_key("GEMINI_API_KEY") else 0
    if env_key("NVIDIA_API_KEY"):
        reserve = min(budget / 2, reserve + 80)

    def wechsel():
        return gemini_rueckfall(f"LLM nicht erreichbar (Zeitbudget {LLM_BUDGET_S} s, Wechsel bei {rest():.0f} s Rest, "
                                f"Reserve {reserve:.0f} s; zuletzt: {ursache[-1] if ursache else '-'})")

    k = env_key("FREELLMAPI_KEY")
    if k:
        kette = [model]
        if os.environ.get("GF_FLASH_LITE_BEREIT") == "1" and not kritik:
            kette.append("gemini-3.5-flash-lite")
        kette = list(dict.fromkeys([*kette, "auto:smart", "auto", RUECKFALL_MODELL]))
        frei = [m for m in kette if _GESPERRT.get(m, 0) <= time.time()]
        if not frei:   # alle gerade gesperrt: kurz auf das erste freie warten, sonst Rueckfall
            m0 = min(kette, key=lambda m: _GESPERRT.get(m, 0))
            warte = _GESPERRT[m0] - time.time()
            if warte <= MAX_WARTEN_S and rest() - warte - reserve > MIN_ANFRAGE_S + 5:
                print(f"  FreeLLMAPI: alle Modelle gesperrt -> warte {warte:.0f} s auf {m0}")
                time.sleep(max(warte, 0))
                frei = [m0]
            else:
                print("  FreeLLMAPI: alle Modelle gerade gesperrt -> Rueckfall Pollinations")
        for m in frei:
            i = 0
            while i < 2:
                verfuegbar = rest()
                if verfuegbar < MIN_ANFRAGE_S:
                    abbruch()
                if verfuegbar - reserve < MIN_ANFRAGE_S:
                    return wechsel()
                try:
                    return _chat(FREELLM_URL, p_s[0], {"Authorization": "Bearer " + k}, m, p_s[1],
                                 timeout=min(75, verfuegbar - reserve))
                except Exception as e:
                    code = _http_code(e)
                    print(f"  FreeLLMAPI {m} Fehler {i+1}/2: {_fehlerart(e)}")
                    if _zu_gross(e):
                        if bei_413(f"FreeLLMAPI {m}"):
                            continue          # gekuerzter (anderer) Request, gleicher Versuch
                        break                 # derselbe Request nicht nochmal -> naechstes Modell
                    ursache.append(f"FreeLLMAPI {m}: {_fehlerart(e)}")
                    if isinstance(e, LLMAntwortFehler) or code in (400, 401, 402, 403, 404):
                        break
                    if code == 429:
                        _GESPERRT[m] = time.time() + SPERRE_429_S
                        break
                    if _ist_timeout(e):
                        _GESPERRT[m] = time.time() + SPERRE_TIMEOUT_S
                        break
                    i += 1
                    if i < 2 and rest() - reserve >= MIN_ANFRAGE_S + 6:
                        pause(6)
    else:
        print("  FREELLMAPI_KEY fehlt -> Fallback Pollinations")
    if _POLL_TOT[0]:
        return gemini_rueckfall(f"LLM nicht erreichbar (FreeLLMAPI: {ursache[-1] if ursache else 'alle gesperrt'}; "
                                "Pollinations lehnt in diesem Lauf ab)")
    # Waechter 17.12.: der anonyme Endpunkt text.pollinations.ai/openai antwortete am 16.12. nur noch 400 (6 von 9 Slots
    # gescheitert). Mit vorhandenem POLLINATIONS_TOKEN (Secret, nutzt schon der Video-Kritiker) den Gen-Endpunkt nehmen;
    # 402 bleibt "tot" (nie bezahlen). Zwei 400 in Folge (nicht "zu gross") = Endpunkt kaputt -> sofort Gemini statt 7 Versuche.
    p_tok = env_key("POLLINATIONS_TOKEN")
    p_url, p_hdr = (POLL_GEN_URL, {"Authorization": "Bearer " + p_tok}) if p_tok else (LLM_URL, {})
    n400 = 0
    i = 0
    while i < versuche:
        verfuegbar = rest()
        if verfuegbar < MIN_ANFRAGE_S:
            abbruch()
        if verfuegbar - reserve < MIN_ANFRAGE_S:
            return wechsel()
        try:
            return _chat(p_url, p_s[0], p_hdr, "openai", p_s[1], timeout=min(75, verfuegbar - reserve))
        except Exception as e:
            print(f"  Pollinations-Fehler {i+1}/{versuche}: {_fehlerart(e)}")
            if _zu_gross(e):
                if bei_413("Pollinations"):
                    continue
                raise LLMZuGross(f"LLM lehnt den Request ab: {ursache[-1]} - unveraendert nicht wiederholt")
            ursache.append(f"Pollinations: {_fehlerart(e)}")
            if isinstance(e, LLMAntwortFehler):
                return gemini_rueckfall(f"LLM nicht erreichbar ({ursache[-1]})")
            if _http_code(e) in (401, 402, 403):   # Entwurf 13.12.: 402 Payment Required -> Wiederholen sinnlos, nichts bezahlen
                _POLL_TOT[0] = True
                return gemini_rueckfall(f"LLM nicht erreichbar: Pollinations lehnt ab ({ursache[-1]}) - nicht wiederholt")
            n400 = n400 + 1 if _http_code(e) == 400 else 0
            if n400 >= 2:
                _POLL_TOT[0] = True
                return gemini_rueckfall(f"LLM nicht erreichbar: Pollinations 2x HTTP 400 ({ursache[-1]}) - Endpunkt aus")
            i += 1
            if i < versuche:
                pause(min(20 * i, max(rest() - max(reserve, MIN_ANFRAGE_S) - 1, 0)))
    return gemini_rueckfall(f"LLM nicht erreichbar (zuletzt: {ursache[-1] if ursache else '-'})")


GEWINNER = ROOT / "gewinner.json"


def gewinner_text(nische):
    """Top-Videos nach echten Views (lernen.py) als Vorbild, schwache als Warnung."""
    if not GEWINNER.exists():
        return ""
    g = json.loads(GEWINNER.read_text(encoding="utf-8")).get(nische, {})
    teile = []
    if g.get("top"):
        teile.append("These hooks/titles performed BEST with real viewers, learn from their style: " + "; ".join(g["top"][:5]))
    if g.get("flop"):
        teile.append("These performed WORST, avoid their style: " + "; ".join(g["flop"][:5]))
    return ("\n".join(teile) + "\n\n") if teile else ""


def verbessern(d, cfg):
    """Zweiter Durchgang: kritisch bewerten und verbessern. Faellt bei Fehlern auf den Entwurf zurueck."""
    prompt = ("You are a strict TikTok editor. Rate this script 1-10 for: hook strength in line 1, clarity, "
              "factual correctness, and whether viewers will watch to the end. Then rewrite it to score 10: "
              "stronger first line (max 10 words, creates curiosity), no filler, same facts, 5-8 lines, 60-85 words, "
              "last line invites comments. If anything is factually doubtful, remove it.\n"
              f"Channel brief: {cfg['auftrag']}\n\nScript JSON:\n{json.dumps(d, ensure_ascii=False)}\n\n"
              'Return ONLY valid JSON: {"score_vorher": n, "titel": "...", "zeilen": ["..."], "caption": "..."}')
    try:
        txt = llm(prompt, system=gehirn.system_prompt(cfg["_nische"], cfg))
        n = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
        z = [str(x).strip() for x in n["zeilen"] if str(x).strip()]
        wc = sum(len(x.split()) for x in z)
        if 4 <= len(z) <= 9 and 45 <= wc <= 110 and n.get("titel"):
            n["zeilen"] = z
            n["entwurf"] = d["zeilen"]
            n["titel"] = d["titel"]  # Titel bleibt der gepruefte (keine Doppelungen/Ueberschreiben)
            print(f"  verbessert (Entwurf-Score {n.get('score_vorher')})")
            return n
    except Exception as e:
        print(f"  Verbessern uebersprungen: {e}")
    return d


def skript(nische, bisher):
    cfg = dict(NICHEN[nische], _nische=nische)
    thema = gehirn.naechstes_thema(nische, cfg, llm)
    print(f"  Thema: {thema}")
    prompt = (cfg["auftrag"] + (f"\n\nTOPIC FOR THIS VIDEO: {thema}" if thema else "") + "\n\nRules: English. 5 to 8 spoken lines, 60 to 85 words in total (about 30 seconds). "
              "Line 1 is a hook that makes people stay (max 10 words). Short, plain sentences. No emojis, no hashtags in the lines. "
              "Last line is a question or call to comment. "
              f"Already used titles, do NOT repeat or paraphrase: {bisher[-30:]}\n\n"
              + gewinner_text(nische) +
              'Return ONLY valid JSON: {"titel": "...", "zeilen": ["...", "..."], "caption": "max 120 chars, no hashtags"}')
    for _ in range(3):
        txt = llm(prompt, system=gehirn.system_prompt(nische, cfg))
        m = re.search(r"\{.*\}", txt, re.S)
        try:
            d = json.loads(m.group(0))
            z = [str(x).strip() for x in d["zeilen"] if str(x).strip()]
            wc = sum(len(x.split()) for x in z)
            if 4 <= len(z) <= 9 and 45 <= wc <= 110 and d.get("titel") and d["titel"] not in bisher:
                d["zeilen"] = z
                d = verbessern(d, cfg)
                ok, probleme = gehirn.faktencheck(d, cfg, llm)
                if ok:
                    d["thema"] = thema
                    return d
                print(f"  Faktencheck NICHT bestanden: {probleme}")
                continue
            print(f"  Skript verworfen (Zeilen {len(z)}, Woerter {wc})")
        except Exception as e:
            print(f"  JSON nicht lesbar: {e}")
    raise RuntimeError("kein brauchbares Skript")


async def sprechen(text, voice, mp3):
    com = edge_tts.Communicate(text, voice, rate="+4%", boundary="WordBoundary")
    woerter = []
    with open(mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                woerter.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return woerter


def ts(t):
    h, rest = divmod(max(t, 0), 3600)
    m, s = divmod(rest, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass(woerter, dauer, kanal, akzent, pfad):
    kopf = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n"
            "[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            "Style: Cap," + SUB_FONT + ",92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,8,2,5,70,70,0,1\n"
            "Style: Tag," + SUB_FONT + ",50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,6,0,1,4,0,8,60,60,170,1\n\n"
            "[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
    ev = [f"Dialogue: 0,{ts(0)},{ts(dauer)},Tag,,0,0,0,,{kanal}"]
    chunks, cur = [], []
    for w in woerter:
        cur.append(w)
        if len(cur) >= 3 or sum(len(x[2]) for x in cur) >= 14 or re.search(r"[.?!,]$", w[2]):
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    for ci, ch in enumerate(chunks):
        ende_chunk = chunks[ci + 1][0][0] if ci + 1 < len(chunks) else dauer - 0.4
        for i, w in enumerate(ch):
            start = w[0]
            ende = ch[i + 1][0] if i + 1 < len(ch) else ende_chunk
            teile = [(f"{{\\c{akzent}}}{x[2].upper()}{{\\c&H00FFFFFF&}}" if j == i else x[2].upper()) for j, x in enumerate(ch)]
            pop = "{\\fscx88\\fscy88\\t(0,110,\\fscx100\\fscy100)}" if i == 0 else ""
            ev.append(f"Dialogue: 1,{ts(start)},{ts(ende)},Cap,,0,0,0,,{pop}{' '.join(teile)}")
    pathlib.Path(pfad).write_text(kopf + "\n".join(ev) + "\n", encoding="utf-8")
    return len(chunks)


def ffjson(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


def qc(ordner):
    ordner = pathlib.Path(ordner)
    v = ordner / "video.mp4"
    res = {"ordner": str(ordner), "ok": True, "fehler": []}
    if not v.exists() or v.stat().st_size < 200_000:
        res["ok"] = False; res["fehler"].append("video fehlt/zu klein"); return res
    pj = json.loads(ffjson(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)]) or "{}")
    streams = {s["codec_type"]: s for s in pj.get("streams", [])}
    dauer = float(pj["format"]["duration"])
    res["dauer_s"] = round(dauer, 1)
    if "video" not in streams or "audio" not in streams:
        res["fehler"].append("Video- oder Audiospur fehlt")
    else:
        if (streams["video"]["width"], streams["video"]["height"]) != (1080, 1920):
            res["fehler"].append("Format nicht 1080x1920")
    if not 18 <= dauer <= 50:
        res["fehler"].append(f"Dauer {dauer:.0f}s ausserhalb 18-50s")
    vd = ffjson(["ffmpeg", "-hide_banner", "-i", str(v), "-af", "volumedetect", "-vn", "-f", "null", os.devnull])
    m = re.search(r"mean_volume: (-?[\d.]+) dB", vd)
    res["mean_volume_db"] = float(m.group(1)) if m else None
    if not m or float(m.group(1)) < -35:
        res["fehler"].append("Ton zu leise/fehlt")
    if (ordner / "sub.ass").read_text(encoding="utf-8").count("Dialogue") < 8:
        res["fehler"].append("zu wenige Untertitel")
    # Nur echte Defekte sperren (kein Bild/Ton, falsches Format); Dauer/Untertitel sind nur Hinweise (Nico 08.12.: reparieren statt sperren)
    hart = [f for f in res["fehler"] if not (f.startswith("Dauer") or f.startswith("zu wenige"))]
    res["hinweise"] = [f for f in res["fehler"] if f not in hart]
    res["fehler"] = hart
    res["ok"] = not hart
    (ordner / "qc.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return res


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]


def bauen(nische, bisher):
    cfg = NICHEN[nische]
    d = skript(nische, bisher)
    ordner = OUT / nische / f"{datetime.date.today():%Y-%m-%d}_{slug(d['titel'])}"
    ordner.mkdir(parents=True, exist_ok=True)
    text = " ".join(d["zeilen"])
    woerter, stimme_art = bilder.stimme(text, cfg, ordner / "voice.mp3",
                                       lambda: asyncio.run(sprechen(text, cfg["voice"], str(ordner / "voice.mp3"))))
    if len(woerter) < 30:
        raise RuntimeError(f"zu wenige Wortzeiten ({len(woerter)})")
    dauer = woerter[-1][1] + 1.2
    ass(woerter, dauer, cfg["kanal"], cfg["akzent"], ordner / "sub.ass")
    system = gehirn.system_prompt(nische, dict(cfg, _nische=nische))
    prompts = bilder.bildprompts(d, cfg, llm, system)
    bilder_liste = bilder.bilder_laden(prompts, ordner, seed0=abs(hash(d["titel"])) % 100000)
    bilder.rendern(ordner, bilder_liste, d["zeilen"], woerter, dauer)
    d["bildprompts"], d["stimme"] = prompts, stimme_art
    (ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    (ordner / "caption.txt").write_text(d["caption"] + "\n" + " ".join(cfg["hashtags"]) + " #fyp\n", encoding="utf-8")
    ergebnis = qc(ordner)
    (ordner / "REVIEW.md").write_text(
        f"# {d['titel']} ({nische})\n\nQC: {'OK' if ergebnis['ok'] else 'FEHLER ' + str(ergebnis['fehler'])} | {ergebnis.get('dauer_s')} s\n\n"
        "**Vor dem Posten:** Text lesen, Fakten pruefen (freies LLM kann Fehler machen), KI-Kennzeichnung in TikTok setzen.\n\n"
        + "\n".join(f"- {z}" for z in d["zeilen"]) + "\n\nFeedback hier eintragen -> LESSONS.md:\n", encoding="utf-8")
    return d["titel"], ergebnis


def run(je, nur):
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    bericht = []
    for n in ([nur] if nur else list(NICHEN)):
        bisher = state.setdefault(n, [])
        for i in range(je):
            if i: time.sleep(25)
            print(f"[{n}] Video {i+1}/{je} ...", flush=True)
            try:
                titel, q, *_ = (team.bauen if NICHEN[n].get('team') else bauen)(n, bisher)
                bisher.append(titel)
                STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
                bericht.append((n, titel, q["ok"], q.get("dauer_s"), q["fehler"]))
                print(f"   -> {titel} | QC {'OK' if q['ok'] else q['fehler']} | {q.get('dauer_s')} s", flush=True)
            except Exception as e:
                bericht.append((n, "-", False, None, [str(e)]))
                print(f"   FEHLER: {e}", flush=True)
    print("\nFERTIG:", sum(1 for b in bericht if b[2]), "von", len(bericht), "ok")


def fill(ziel, max_neu=4):
    konten = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
    posted = json.loads((ROOT / "posted.json").read_text(encoding="utf-8")) if (ROOT / "posted.json").exists() else {}
    for name, k in konten.items():
        if not k.get("aktiv"):
            continue
        for n in k["nischen"]:
            offen = sum(1 for q in (OUT / n).glob("*/qc.json")
                        if str(q.parent) not in posted and json.loads(q.read_text(encoding="utf-8")).get("ok"))
            fehlt = min(max(ziel - offen, 0), max_neu)
            print(f"[{name}/{n}] Queue {offen}, baue {fehlt}", flush=True)
            if fehlt:
                run(fehlt, n)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "fill":
        fill(int(a[a.index("--ziel") + 1]) if "--ziel" in a else 6)
        sys.exit()
    if a and a[0] == "qc":
        print(json.dumps(qc(a[1]), indent=1, ensure_ascii=False))
    else:
        je = int(a[a.index("--je") + 1]) if "--je" in a else 3
        nur = a[a.index("--nische") + 1] if "--nische" in a else None
        run(je, nur)
