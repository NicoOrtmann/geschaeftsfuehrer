"""Ton fuer die Themenkarten-Videos (31.12.): Sprechfluss (Pausen, Tempo) und Mischung mit Messung.
Nico: 'Die Stimme ist zu langsam fuer die Hintergrundmusik, die Musik uebertoent alles, es fliesst nicht.'

Stimme und Musik+Effekte entstehen als getrennte Spuren (ton_stimme.wav, ton_bett.wav). So laesst sich der Abstand
waehrend der Sprache messen, statt ihn aus Lautstaerke-Faktoren zu vermuten."""
import json, pathlib, re, subprocess, wave

import numpy as np

SR = 44100
# Tempo in Zeichen je Sekunde Sprechstrecke, Zahlen ausgeschrieben gezaehlt (Woerter/Minute taeuschen bei Zahlen).
ZS = (16.5, 17.5)
ZS_ZIEL = 17.0
TEMPO_MAX = 1.15
PAUSE_INNEN, PAUSE_SATZ, PAUSE_FRAGE = 0.14, (0.18, 0.22), 0.33   # Obergrenzen 0,15 / 0,25 / 0,35 s
BLENDE = 0.012
ABSTAND_ZIEL = 30.0    # dB Stimme ueber Musik+Effekten waehrend der Sprache (alt gemessen rund 30: nicht lauter als damals; Pflicht >= 20)
ABSTAND_HART = 16.0    # darunter wird nie veroeffentlicht
ANHEBEN = 6.0          # in Sprechpausen ab LUECKE Sekunden so viel lauter
LUECKE = 0.6


def lesen(pfad, sr=SR):
    roh = subprocess.run(["ffmpeg", "-v", "error", "-i", str(pfad), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(roh, np.float32).astype(np.float64)


def schreiben(pfad, x, sr=SR):
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- Aussprache: fuer die Stimme ausgeschrieben, im Bild kurz
_EINER = ["null", "eins", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun", "zehn", "elf", "zwölf", "dreizehn",
          "vierzehn", "fünfzehn", "sechzehn", "siebzehn", "achtzehn", "neunzehn"]
_ZEHNER = ["", "", "zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig"]
_MONAT = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")
_KURZ = {"GB": "Gigabyte", "MB": "Megabyte", "TB": "Terabyte", "€": "Euro", "$": "Dollar", "%": "Prozent", "ca.": "circa",
         "z.B.": "zum Beispiel", "3DCenter": "drei D Center", "Duck.ai": "Dack Punkt ei ei", "udm": "u d m"}


def zahlwort(n):
    if n < 20:
        return _EINER[n]
    if n < 100:
        e, z = n % 10, _ZEHNER[n // 10]
        return (("ein" if e == 1 else _EINER[e]) + "und" + z) if e else z
    if n < 1000000:
        g, name = (1000, "tausend") if n >= 1000 else (100, "hundert")
        v, r = divmod(n, g)
        return ("ein" if v == 1 else zahlwort(v)) + name + (zahlwort(r) if r else "")
    v, r = divmod(n, 1000000)
    return ("eine Million" if v == 1 else zahlwort(v) + " Millionen") + (" " + zahlwort(r) if r else "")


def _sprich(wort, danach):
    """Ein Wort der Anzeige -> so wie es gesprochen wird (kann mehrere Woerter sein)."""
    vor, kern, nach = re.match(r'^([„"(]*)(.*?)([.,!?:;“")]*)$', wort).groups()
    if nach.startswith(".") and kern + "." in _KURZ:
        kern, nach = kern + ".", nach[1:]
    if kern in _KURZ:
        return vor + _KURZ[kern] + nach
    d = re.fullmatch(r"(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?([%€$]?)", kern)
    if not d:
        return vor + re.sub(r"\bGB\b", "Gigabyte", kern) + nach
    n = int(d.group(1).replace(".", ""))
    if nach.startswith(".") and (danach.startswith(_MONAT) or danach == "bis"):   # 'vom 15. bis 27. Dezember'
        return vor + {1: "ersten", 3: "dritten", 7: "siebten", 8: "achten"}.get(n, zahlwort(n) + ("ten" if n < 20 else "sten")) + nach[1:]
    if 1100 <= n <= 1999 and "." not in d.group(1):   # Jahreszahl
        text = zahlwort(n // 100) + "hundert" + (zahlwort(n % 100) if n % 100 else "")
    else:
        text = zahlwort(n)
    if d.group(2):
        text += " Komma " + " ".join(_EINER[int(z)] for z in d.group(2))
    if d.group(3):
        text += " " + _KURZ[d.group(3)]
    return vor + text + nach


def ausschreiben(zeilen):
    """-> (gesprochene Zeilen, je Anzeigewort die Zahl der gesprochenen Woerter)"""
    out, anzahl = [], []
    for z in zeilen:
        worte = z.split()
        gesprochen = [_sprich(w, worte[i + 1] if i + 1 < len(worte) else "") for i, w in enumerate(worte)]
        anzahl += [len(g.split()) for g in gesprochen]
        out.append(" ".join(gesprochen))
    return out, anzahl


def zurueck(woerter, zeilen, anzahl):
    """Wortzeiten der gesprochenen Fassung auf die Woerter der Anzeige legen."""
    if len(woerter) != sum(anzahl):
        raise RuntimeError(f"Wortzeiten passen nicht zum Sprechtext ({len(woerter)} statt {sum(anzahl)})")
    i, out = 0, []
    for wort, n in zip(" ".join(zeilen).split(), anzahl):
        out.append((woerter[i][0], woerter[i + n - 1][1], wort))
        i += n
    return out


# ---------------------------------------------------------------- Pausen und Tempo
def zeichen_je_sekunde(woerter):
    spanne = woerter[-1][1] - woerter[0][0] if woerter else 0
    return len(" ".join(w[2] for w in woerter)) / spanne if spanne > 0 else 0.0


def ruhe(x, sr=SR, mindest=0.08):
    """[(start, ende)] ohne Sprache, am tatsaechlichen Pegel: leise Abschnitte samt Atmern und Ausklang."""
    n = int(sr * 0.005)
    teile = len(x) // n
    if not teile:
        return []
    rms = np.sqrt(np.mean(x[:teile * n].reshape(teile, n) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(rms / max(np.percentile(rms, 95), 1e-6))
    leise = db < -30

    def laeufe(maske):
        rand = np.flatnonzero(np.diff(np.r_[0, maske.astype(int), 0]))
        return list(zip(rand[::2], rand[1::2]))
    for a, b in laeufe(~leise):   # Atmer: kurz, deutlich unter Sprachpegel, rundum still
        if 0 < a and b < teile and (b - a) * n / sr <= 0.45 and db[a:b].max() < -18:
            leise[a:b] = True
    return [(a * n / sr, b * n / sr) for a, b in laeufe(leise) if (b - a) * n / sr >= mindest]


def _anfuegen(links, rechts, davor):
    """Anhaengen mit kurzer Ueberblendung; `davor` sind die Samples vor `rechts` im Original."""
    k = int(BLENDE * SR)
    if len(links) >= k and len(davor) == k:
        f = np.linspace(0, 1, k)
        links = links.copy()
        links[-k:] = links[-k:] * (1 - f) + davor * f
    return np.concatenate([links, rechts])


def pausen_kuerzen(wav, woerter, ziel):
    """Im Satz hoechstens 0,15 s, am Satzende 0,18-0,25 s, nach einer Frage bis 0,35 s. Wortzeiten gehen mit."""
    x = lesen(wav)
    dauer = len(x) / SR
    still = ruhe(x)
    schnitte, einschub = [], []   # (von, bis) entfernt, (stelle, laenge) eingefuegt
    for a, b in still:
        if a <= 0.01:
            schnitte.append((0.0, max(0.0, b - 0.03)))
            continue
        if b >= dauer - 0.01:
            schnitte.append((min(dauer, a + 0.15), dauer))
            continue
        vorher = next((t for s, _, t in reversed(woerter) if s < a + 0.02), "").rstrip('“")')
        lang = b - a
        if vorher.endswith("?"):
            soll = min(lang, PAUSE_FRAGE)
        elif vorher.endswith((".", "!", ":")):
            soll = min(max(lang, PAUSE_SATZ[0]), PAUSE_SATZ[1])
        else:
            soll = min(lang, PAUSE_INNEN)
        if lang - soll > 0.005:
            schnitte.append((a + soll / 2, b - soll / 2))
        elif soll - lang > 0.005:
            einschub.append(((a + b) / 2, soll - lang))
    k = int(BLENDE * SR)
    stellen = sorted([(int(a * SR), int(b * SR), 0) for a, b in schnitte if b > a]
                     + [(int(t * SR), int(t * SR), int(l * SR)) for t, l in einschub])
    out, pos = x[:0], 0
    for a, b, extra in stellen:
        out = _anfuegen(out, x[pos:a], x[max(0, pos - k):pos])
        if extra:
            out = np.concatenate([out, np.zeros(extra)])
        pos = b
    out = _anfuegen(out, x[pos:], x[max(0, pos - k):pos])

    def zeit(t):
        return t - sum(min(max(t - a, 0.0), b - a) for a, b in schnitte) + sum(l for s, l in einschub if s <= t)
    neu = []
    for s, e, w in woerter:   # gemeldete Zeiten an den hoerbaren Anfang und das hoerbare Ende setzen
        for a, b in still:
            if a - 0.01 <= s < b:
                s = b
        for a, b in still:
            if s < a < e:
                e = a
                break
        neu.append((round(zeit(s), 3), round(zeit(max(e, s + 0.04)), 3), w))
    schreiben(ziel, out)
    return ziel, neu


def sprechfluss(wav, woerter, ordner):
    """Erst Pausen kuerzen, dann den Rest tonhoehentreu straffen (hoechstens 1,15). Ziel verfehlt: melden, nicht sperren."""
    ordner = pathlib.Path(ordner)
    wav2, w = pausen_kuerzen(wav, woerter, ordner / "stimme_fluss.wav")
    ist = zeichen_je_sekunde(w)
    f = min(TEMPO_MAX, ZS_ZIEL / ist) if ist else 1.0
    if f > 1.01:
        ziel = ordner / "stimme_tempo.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav2), "-af", f"atempo={f:.6f}", "-ar", str(SR), "-ac", "1",
                        str(ziel)], check=True)
        wav2, w = ziel, [(round(s / f, 3), round(e / f, 3), t) for s, e, t in w]
    ende = zeichen_je_sekunde(w)
    print(f"  Sprechfluss: {zeichen_je_sekunde(woerter):.1f} -> {ende:.1f} Zeichen/s")
    if not ZS[0] <= ende <= ZS[1]:
        print(f"  Sprechtempo ausserhalb {ZS[0]}-{ZS[1]} Zeichen/s ({ende:.1f}) - nur protokolliert")
    return wav2, w


def lufs(x, sr=SR):
    """Integrierte Lautheit. -99 = praktisch still."""
    if not len(x) or np.abs(x).max() < 1e-5:
        return -99.0
    p = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-", "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"], input=x.astype(np.float32).tobytes(), capture_output=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr.decode("utf-8", "replace"))
    if not m:
        raise RuntimeError("Lautheit: Messung fehlgeschlagen")
    wert = float(json.loads(m.group(0))["input_i"])
    return wert if wert > -99 else -99.0


def sprachmaske(woerter, n, sr=SR):
    maske = np.zeros(n, bool)
    for s, e, _ in woerter:
        maske[int(max(0, s) * sr):int(e * sr)] = True
    return maske


def abstand(stimme, bett, woerter, sr=SR):
    """LUFS(Stimme) - LUFS(Musik+Effekte), beide nur dort gemessen, wo gesprochen wird."""
    n = min(len(stimme), len(bett))
    m = sprachmaske(woerter, n, sr)
    return lufs(stimme[:n][m], sr) - lufs(bett[:n][m], sr)


def huellkurve(woerter, n, sr=SR):
    """1 waehrend der Sprache, +ANHEBEN dB in laengeren Pausen. Weich: Absenken 0,2 s vor dem Wort, Anheben ueber 0,4 s."""
    bloecke = []
    for s, e, _ in woerter:
        if bloecke and s - bloecke[-1][1] < LUECKE:
            bloecke[-1][1] = e
        else:
            bloecke.append([s, e])
    t = np.arange(n) / sr
    nah = np.zeros(n)
    for s, e in bloecke:
        nah = np.maximum(nah, np.clip(np.minimum((t - (s - 0.2)) / 0.2, ((e + 0.4) - t) / 0.4), 0, 1))
    hoch = 10 ** (ANHEBEN / 20)
    return hoch + (1 - hoch) * nah


def mischen(ordner, voice, woerter, musik, effekte, dauer):
    """Schreibt ton_stimme.wav, ton_bett.wav, ton_mix.wav. effekte = [(t, datei, gewicht 0..1)].
    -> {"abstand": dB, "stimme": LUFS, "bett": LUFS}"""
    ordner = pathlib.Path(ordner)
    n = int(round(dauer * SR))
    v = lesen(voice)[:n]
    stimme = np.pad(v, (0, n - len(v)))
    maske = sprachmaske(woerter, n)
    pegel = lufs(stimme[maske])
    bett = np.zeros(n)
    if musik:
        m = lesen(musik)
        if len(m) < n:   # weich aneinanderhaengen
            kreuz = SR
            while len(m) < n:
                k = min(kreuz, len(m) // 2)
                f = np.linspace(0, 1, k)
                zweite = lesen(musik)
                m = np.concatenate([m[:-k], m[-k:] * (1 - f) + zweite[:k] * f, zweite[k:]])
        m = m[:n].copy()
        roh = lufs(m[maske])
        if roh > -99:
            m *= 10 ** ((pegel - ABSTAND_ZIEL - roh) / 20)
        bett = m * huellkurve(woerter, n)
    spitze = np.abs(stimme).max() or 1.0
    for t, datei, gewicht in effekte:
        x = lesen(datei)[:int(1.5 * SR)]
        if not len(x) or not np.abs(x).max():
            continue
        a = int(max(0, t) * SR)
        e = min(n, a + len(x))
        if e > a:   # Effekt-Spitze hoechstens ein Fuenftel der Stimm-Spitze
            bett[a:e] += x[:e - a] / np.abs(x).max() * spitze * 0.2 * gewicht
    ein, aus = int(0.25 * SR), min(n, int(1.5 * SR))
    bett[:ein] *= np.linspace(0, 1, ein)[:n]
    bett[-aus:] *= np.linspace(1, 0, aus) ** 2
    wert = abstand(stimme, bett, woerter)
    if wert < ABSTAND_ZIEL - 4 and np.abs(bett).max():   # Effekte oder ein dichtes Stueck: das ganze Bett absenken
        bett *= 10 ** ((wert - ABSTAND_ZIEL) / 20)
        wert = abstand(stimme, bett, woerter)
    schreiben(ordner / "ton_stimme.wav", stimme)
    schreiben(ordner / "ton_bett.wav", bett)
    mix = stimme + bett
    schreiben(ordner / "ton_mix.wav", mix / max(1.0, np.abs(mix).max() / 0.98))
    return {"abstand": round(float(wert), 1), "stimme": round(float(pegel), 1), "bett": round(float(pegel - wert), 1)}


def pruefen(werte):
    """Hartes Tor, unabhaengig von Noten."""
    import kritiker_check
    if werte["abstand"] < ABSTAND_HART:
        raise kritiker_check.HarteSperre(f"Musik/Effekte nur {werte['abstand']} dB unter der Stimme (Pflicht {ABSTAND_HART:.0f} dB)")


def einsetzen(video, mix):
    """Tonspur des Videos durch die Mischung ersetzen, Bild unveraendert."""
    video = pathlib.Path(video)
    tmp = video.with_name(video.stem + ".ton.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(mix), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
                    str(tmp)], check=True)
    tmp.replace(video)
