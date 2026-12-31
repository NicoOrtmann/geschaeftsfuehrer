"""Ton fuer die Themenkarten-Videos (31.12.): Sprechfluss (Pausen, Tempo) und Mischung mit Messung.
Nico: 'Die Stimme ist zu langsam fuer die Hintergrundmusik, die Musik uebertoent alles, es fliesst nicht.'

Stimme und Musik+Effekte entstehen als getrennte Spuren (ton_stimme.wav, ton_bett.wav). So laesst sich der Abstand
waehrend der Sprache messen, statt ihn aus Lautstaerke-Faktoren zu vermuten."""
import json, pathlib, re, subprocess, wave

import numpy as np

SR = 44100
MAX_PAUSE, REST_PAUSE = 0.35, 0.30
WPM = (155, 170)
WPM_ZIEL = 162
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


def wpm(woerter):
    spanne = woerter[-1][1] - woerter[0][0] if woerter else 0
    return len(woerter) / spanne * 60 if spanne > 0 else 0.0


def stillen(x, sr=SR, schwelle_db=-42.0, mindest=MAX_PAUSE):
    """[(start, ende)] leiser Abschnitte ab `mindest` Sekunden. Schwelle relativ zur Spitze."""
    n = int(sr * 0.01)
    teile = len(x) // n
    if not teile:
        return []
    rms = np.sqrt(np.mean(x[:teile * n].reshape(teile, n) ** 2, axis=1))
    leise = rms < max(rms.max() * 10 ** (schwelle_db / 20), 1e-5)
    out, start = [], None
    for i, l in enumerate([*leise, False]):
        if l and start is None:
            start = i
        elif not l and start is not None:
            if (i - start) * n / sr > mindest:
                out.append((start * n / sr, i * n / sr))
            start = None
    return out


def pausen_kuerzen(wav, woerter, ziel):
    """Pausen ueber MAX_PAUSE auf REST_PAUSE. Geschnitten wird nur Stille, die Wortzeiten ruecken um genau das Geschnittene mit."""
    x = lesen(wav)
    dauer = len(x) / SR
    schnitte = []
    for a, b in stillen(x):
        if a <= 0.02:                        # Vorlauf
            schnitte.append((0.0, b - 0.05))
        elif b >= dauer - 0.02:              # Nachlauf
            schnitte.append((a + REST_PAUSE, b))
        else:
            schnitte.append((a + REST_PAUSE / 2, b - REST_PAUSE / 2))
    schnitte = [(a, b) for a, b in schnitte if b - a > 0.01]
    behalten = np.ones(len(x), bool)
    for a, b in schnitte:
        behalten[int(a * SR):int(b * SR)] = False
    zeit = lambda t: t - sum(min(max(t - a, 0.0), b - a) for a, b in schnitte)
    neu = [(round(zeit(s), 3), round(max(zeit(e), zeit(s) + 0.02), 3), w) for s, e, w in woerter]
    schreiben(ziel, x[behalten])
    return ziel, neu


def sprechfluss(wav, woerter, ordner):
    """Pausen kuerzen, dann nur wenn noetig das Tempo auf WPM bringen (atempo: gleiche Tonhoehe, Wortzeiten mitgeteilt)."""
    ordner = pathlib.Path(ordner)
    wav2, w = pausen_kuerzen(wav, woerter, ordner / "stimme_fluss.wav")
    ist = wpm(w)
    if ist and not WPM[0] <= ist <= WPM[1]:
        f = min(1.2, max(0.92, WPM_ZIEL / ist))
        ziel = ordner / "stimme_tempo.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav2), "-af", f"atempo={f:.6f}", "-ar", str(SR), "-ac", "1",
                        str(ziel)], check=True)
        wav2, w = ziel, [(round(s / f, 3), round(e / f, 3), t) for s, e, t in w]
    print(f"  Sprechfluss: {wpm(woerter):.0f} -> {wpm(w):.0f} Woerter/Min")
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
