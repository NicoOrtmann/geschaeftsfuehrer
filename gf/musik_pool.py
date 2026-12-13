"""S3 (13.12.2026): Musik-Pool je Kanal, komplett selbst erzeugt (numpy-Synthese, keine Samples, keine fremden Stuecke)
-> Rechte eindeutig ('eigen'). Erzeugt studio/public/musik_s3/<kanal>_<nr>_<name>.mp3 und gf/musik_pool.json.

    py -B gf/musik_pool.py          # fehlende Stuecke erzeugen, Manifest schreiben
    py -B gf/musik_pool.py --neu    # alle neu erzeugen

Jedes Stueck: 72 s, nahtlos loopbar genug (Fade 1,5 s), -18 LUFS-Bereich (die Mischung regelt Remotion, die Endlautheit
looks.lautheit_normalisieren)."""
import hashlib, json, os, pathlib, subprocess, sys, wave
import numpy as np

G = pathlib.Path(__file__).resolve().parent
ZIEL = G.parent / "studio" / "public" / "musik_s3"
MANIFEST = G / "musik_pool.json"
SR, DAUER = 44100, 72.0
VERSION = 1

f = lambda m: 440.0 * 2 ** ((m - 69) / 12)

# Stil-Definitionen: Akkorde (MIDI), Tempo, Instrumente. looks = passende Looks (Auswahl bevorzugt sie, Pflicht ist es nicht).
STUECKE = {
    "ai-tricks": [
        ("lofi_kreide", dict(bpm=84, akk=[[57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65], [52, 55, 59, 62]], pad="saege_weich", lead="pluck", drums="lofi", knistern=True), ["papier"]),
        ("synth_arp", dict(bpm=112, akk=[[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 55]], pad="saege", lead="arp", drums="four"), ["neon"]),
        ("chip_pixel", dict(bpm=128, akk=[[60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]], pad=None, lead="chip", drums="chip"), ["papier", "bloecke"]),
        ("pluck_pop", dict(bpm=104, akk=[[48, 55, 60, 64], [45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59]], pad="sinus", lead="pluck", drums="clap"), ["bloecke"]),
        ("minimal_tech", dict(bpm=122, akk=[[45, 48, 52], [45, 48, 52], [43, 47, 50], [41, 45, 48]], pad="sinus", lead="blip", drums="four"), ["neon"]),
        ("marimba_denk", dict(bpm=96, akk=[[60, 64, 67, 71], [57, 60, 64, 67], [62, 65, 69, 72], [55, 59, 62, 65]], pad=None, lead="marimba", drums="leicht"), ["papier", "bloecke"]),
        ("bounce_klatsch", dict(bpm=116, akk=[[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 60]], pad="saege_weich", lead="pluck", drums="clap"), ["bloecke"]),
        ("glas_ambient", dict(bpm=90, akk=[[52, 59, 64, 67], [48, 55, 60, 64], [50, 57, 62, 65], [47, 54, 59, 62]], pad="sinus", lead="glocke", drums="leicht"), ["neon", "papier"]),
    ],
    "geschichte": [
        ("archiv_drone", dict(bpm=60, akk=[[38, 45, 50, 53], [34, 41, 46, 50], [36, 43, 48, 51], [33, 40, 45, 48]], pad="saege_weich", lead=None, drums="herz"), ["akte", "zaehler"]),
        ("spannung_streicher", dict(bpm=72, akk=[[45, 52, 57, 60], [46, 53, 58, 61], [44, 51, 56, 59], [45, 52, 57, 60]], pad="streicher", lead=None, drums="pauke"), ["akte"]),
        ("uhr_tick", dict(bpm=80, akk=[[40, 47, 52, 55], [41, 48, 53, 56], [38, 45, 50, 53], [40, 47, 52, 55]], pad="sinus", lead=None, drums="tick"), ["zaehler"]),
        ("spieluhr_moll", dict(bpm=76, akk=[[57, 60, 64], [53, 57, 60], [55, 58, 62], [52, 55, 59]], pad="sinus", lead="glocke", drums=None), ["akte", "karte"]),
        ("herzschlag_puls", dict(bpm=66, akk=[[36, 43, 48, 51], [36, 43, 48, 51], [35, 42, 47, 50], [33, 40, 45, 48]], pad="saege_weich", lead=None, drums="herz"), ["zaehler"]),
        ("klavier_tief", dict(bpm=70, akk=[[45, 48, 52, 57], [41, 45, 48, 53], [43, 46, 50, 55], [40, 44, 47, 52]], pad=None, lead="klavier", drums=None), ["akte", "karte"]),
        ("reise_puls", dict(bpm=88, akk=[[43, 50, 55, 58], [41, 48, 53, 57], [39, 46, 51, 55], [38, 45, 50, 54]], pad="streicher", lead="pluck", drums="pauke"), ["karte"]),
        ("noir_akkorde", dict(bpm=78, akk=[[45, 52, 55, 60], [50, 53, 57, 60], [43, 50, 53, 58], [44, 51, 55, 59]], pad="saege_weich", lead="klavier", drums="besen"), ["akte", "karte"]),
    ],
}


def _env(n, a, r):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t * r)


def _ton(art, freq, n, rng):
    t = np.arange(n) / SR
    if art == "sinus":
        return np.sin(2 * np.pi * freq * t)
    if art in ("saege", "saege_weich"):
        h = 6 if art == "saege" else 3
        return sum(np.sin(2 * np.pi * freq * k * t * (1 + rng.uniform(-0.0008, 0.0008))) / k for k in range(1, h + 1)) * 0.6
    if art == "streicher":
        vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t)
        return sum(np.sin(2 * np.pi * freq * k * t * vib) / (k ** 1.3) for k in range(1, 6)) * 0.55
    if art == "chip":
        return np.sign(np.sin(2 * np.pi * freq * t)) * 0.35
    if art == "glocke":
        return (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 2.76 * t) + 0.25 * np.sin(2 * np.pi * freq * 5.4 * t)) * 0.6
    if art == "marimba":
        return np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 4 * t)
    if art == "klavier":
        return sum(np.sin(2 * np.pi * freq * k * t) * np.exp(-t * k * 1.2) / k for k in range(1, 7))
    return np.sin(2 * np.pi * freq * t)   # pluck/arp/blip


def _drum(art, n, rng):
    t = np.arange(n) / SR
    if art == "kick":
        return np.sin(2 * np.pi * (45 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9)
    if art == "hat":
        return rng.standard_normal(n) * np.exp(-t * 60) * 0.25
    if art == "clap":
        return rng.standard_normal(n) * (np.exp(-t * 30) + 0.5 * np.exp(-np.maximum(0, t - 0.012) * 30)) * 0.35
    if art == "tick":
        return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 300) * 0.5
    if art == "herz":
        return np.sin(2 * np.pi * 55 * t) * np.exp(-t * 14) * 0.9
    if art == "pauke":
        return np.sin(2 * np.pi * (70 + 30 * np.exp(-t * 12)) * t) * np.exp(-t * 4) * 0.7
    if art == "besen":
        return rng.standard_normal(n) * np.exp(-t * 14) * 0.12
    return np.zeros(n)


def _setze(out, pos, sig, gain):
    s = int(pos * SR)
    if s >= len(out):
        return
    e = min(len(out), s + len(sig))
    out[s:e] += gain * sig[:e - s]


def erzeugen(name, p, seed):
    rng = np.random.default_rng(seed)
    n = int(SR * DAUER)
    out = np.zeros(n)
    beat = 60 / p["bpm"]
    takt = beat * 4
    akk = p["akk"]
    # Flaeche: ein Akkord je Takt (2 Takte bei langsamen Stuecken)
    laenge = takt * (2 if p["bpm"] < 80 else 1)
    k = 0
    while k * laenge < DAUER:
        a = akk[k % len(akk)]
        m = int(min(laenge + 0.8, DAUER - k * laenge) * SR)
        if p.get("pad") and m > 0:
            env = np.minimum(1, np.arange(m) / (0.4 * SR)) * np.minimum(1, (m - np.arange(m)) / (0.6 * SR))
            for note in a:
                _setze(out, k * laenge, _ton(p["pad"], f(note), m, rng) * env, 0.055)
        k += 1
    # Melodie/Lead: Achtel-Muster aus den Akkordtoenen, eine Oktave hoeher, mit leichter Zufallsvariation (Seed)
    if p.get("lead"):
        schritt = beat / (4 if p["lead"] == "arp" else 2)
        muster = rng.permutation(8)
        i = 0
        while i * schritt < DAUER - 0.5:
            a = akk[int(i * schritt / laenge) % len(akk)]
            if p["lead"] in ("arp", "chip", "blip") or rng.random() < 0.55:
                note = a[muster[i % 8] % len(a)] + 12
                m = int(min(schritt * (1.6 if p["lead"] in ("klavier", "glocke") else 0.9), DAUER - i * schritt) * SR)
                r = {"pluck": 7, "arp": 10, "chip": 6, "blip": 18, "marimba": 9, "glocke": 3, "klavier": 2.5}.get(p["lead"], 6)
                art = {"pluck": "saege_weich", "arp": "saege", "blip": "sinus"}.get(p["lead"], p["lead"])
                _setze(out, i * schritt, _ton(art, f(note), m, rng) * _env(m, 0.004, r), 0.07)
            i += 1
    # Rhythmus
    d = p.get("drums")
    if d:
        nd = int(0.6 * SR)
        schlaege = int(DAUER / beat)
        for b in range(schlaege):
            pos = b * beat
            if d in ("four", "chip"):
                _setze(out, pos, _drum("kick", nd, rng), 0.5)
                _setze(out, pos + beat / 2, _drum("hat", nd, rng), 0.5)
            elif d == "lofi":
                if b % 4 in (0, 2):
                    _setze(out, pos + (0.02 if b % 4 == 2 else 0), _drum("kick", nd, rng), 0.45)
                if b % 4 in (1, 3):
                    _setze(out, pos, _drum("clap", nd, rng), 0.3)
                _setze(out, pos + beat / 2, _drum("hat", nd, rng), 0.3)
            elif d == "clap":
                if b % 2 == 0:
                    _setze(out, pos, _drum("kick", nd, rng), 0.45)
                else:
                    _setze(out, pos, _drum("clap", nd, rng), 0.45)
            elif d == "leicht":
                if b % 4 == 0:
                    _setze(out, pos, _drum("kick", nd, rng), 0.3)
                _setze(out, pos + beat / 2, _drum("hat", nd, rng), 0.2)
            elif d == "tick":
                _setze(out, pos, _drum("tick", nd, rng), 0.5)
                _setze(out, pos + beat / 2, _drum("tick", nd, rng), 0.25)
            elif d == "herz":
                if b % 2 == 0:
                    _setze(out, pos, _drum("herz", nd, rng), 0.6)
                    _setze(out, pos + 0.22, _drum("herz", nd, rng), 0.4)
            elif d == "pauke":
                if b % 4 == 0:
                    _setze(out, pos, _drum("pauke", nd, rng), 0.55)
            elif d == "besen":
                _setze(out, pos, _drum("besen", nd, rng), 0.5)
    if p.get("knistern"):
        out += (rng.random(n) < 0.0006) * rng.uniform(-0.25, 0.25, n)
    out /= (np.abs(out).max() + 1e-9)
    out *= 0.7
    fade = int(1.5 * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def main(neu=False, schreiben=True):
    ZIEL.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for kanal, liste in STUECKE.items():
        manifest[kanal] = []
        for nr, (name, p, looks) in enumerate(liste):
            seed = 1000 * (1 if kanal == "ai-tricks" else 2) + nr
            datei = f"musik_s3/{'tryai' if kanal == 'ai-tricks' else 'echoes'}_{nr}_{name}.mp3"
            pfad = ZIEL.parent / datei
            if neu or not pfad.exists():
                roh = pfad.with_name(pfad.stem + ".roh.wav")
                tmp = pfad.with_name(pfad.stem + ".tmp.mp3")
                sig = erzeugen(name, p, seed)
                with wave.open(str(roh), "wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
                    w.writeframes((sig * 32767).astype(np.int16).tobytes())
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(roh), "-af", "lowpass=f=9000,aecho=0.8:0.8:90:0.18,loudnorm=I=-20:TP=-2:LRA=11",
                                "-ac", "2", "-b:a", "160k", str(tmp)], check=True)
                roh.unlink()
                os.replace(tmp, pfad)   # Review 13.12.: nie eine halbe Datei als "vorhanden" liegen lassen
                print(f"  erzeugt {datei}")
            manifest[kanal].append({"datei": datei, "titel": name, "lizenz": "eigen", "looks": looks, "bpm": p["bpm"],
                                    "bytes": pfad.stat().st_size, "sha256": hashlib.sha256(pfad.read_bytes()).hexdigest(),
                                    "herkunft": f"selbst erzeugt: gf/musik_pool.py v{VERSION}, Seed {seed}, reine numpy-Synthese ohne Samples"})
    neu = json.dumps(manifest, indent=1, ensure_ascii=False)
    if schreiben and (not MANIFEST.exists() or MANIFEST.read_text(encoding="utf-8") != neu):
        MANIFEST.write_text(neu, encoding="utf-8")
    print(f"Manifest: {MANIFEST} ({sum(len(v) for v in manifest.values())} Stuecke)")


if __name__ == "__main__":
    main(neu="--neu" in sys.argv)
