"""S3 (13.12.2026): Klang-Signaturen je Look, selbst erzeugt (numpy, keine Samples) -> Rechte eindeutig ('eigen').
Erzeugt studio/public/sfx_s3/<name>.mp3 deterministisch; nicht im Repo, bei Bedarf erzeugt (< 2 s).
    py -B gf/sfx_pool.py
"""
import os, pathlib, subprocess, wave
import numpy as np

G = pathlib.Path(__file__).resolve().parent
ZIEL = G.parent / "studio" / "public" / "sfx_s3"
SR = 44100


def _t(d):
    return np.arange(int(SR * d)) / SR


def holz(tief=False):   # Holzblock: kurze, gedaempfte Partialtoene + Anschlagrauschen
    t = _t(0.35)
    f0 = 420 if tief else 780
    s = sum(a * np.sin(2 * np.pi * f0 * k * t) * np.exp(-t * (38 + 12 * k)) for k, a in ((1, 1), (2.76, 0.45), (5.4, 0.2)))
    rng = np.random.default_rng(3 if tief else 4)
    return s + 0.3 * rng.standard_normal(len(t)) * np.exp(-t * 220)


def beep():   # Terminal-Piep: zwei kurze Rechtecktoene
    t = _t(0.16)
    ton = lambda f, d: np.sign(np.sin(2 * np.pi * f * _t(d))) * np.minimum(1, (d - _t(d)) / 0.01)
    return np.concatenate([ton(1320, 0.06), np.zeros(int(SR * 0.03)), ton(1760, 0.07)]) * 0.35


def stift():   # Stiftstrich auf Papier: bandbegrenztes Rauschen mit Kratz-Modulation
    t = _t(0.32)
    rng = np.random.default_rng(5)
    n = np.convolve(rng.standard_normal(len(t)), np.ones(6) / 6, "same") - np.convolve(rng.standard_normal(len(t)), np.ones(40) / 40, "same")
    return n * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t)) * np.minimum(1, t / 0.03) * np.minimum(1, (t[-1] - t) / 0.08)


def tick(tief=False):   # Uhr-Tick fuer die Zaehler-Doku
    t = _t(0.12)
    f = 1600 if tief else 3200
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 180) + 0.4 * np.sin(2 * np.pi * f * 1.5 * t) * np.exp(-t * 260)


def pin():   # Kartennadel: kurzer heller Klick mit Nachklang
    t = _t(0.4)
    return np.sin(2 * np.pi * 2093 * t) * np.exp(-t * 14) * 0.5 + np.sin(2 * np.pi * 3136 * t) * np.exp(-t * 30) * 0.3


SPITZE = {"beep": 0.16}   # Spitzen ~ -16 dB wie die vorhandenen Kanal-Klaenge (pop), Piep leiser wegen Rechteck-Energie
KLAENGE = {"holz": lambda: holz(), "holz_tief": lambda: holz(True), "beep": beep, "stift": stift, "tick": lambda: tick(),
           "tick_tief": lambda: tick(True), "pin": pin}


def main():
    ZIEL.mkdir(parents=True, exist_ok=True)
    for name, f in KLAENGE.items():
        ziel = ZIEL / f"{name}.mp3"
        if ziel.exists() and ziel.stat().st_size > 0:
            continue
        sig = f()
        sig = sig / (np.abs(sig).max() + 1e-9) * SPITZE.get(name, 0.17)   # Rechteck-Piep hat viel Energie -> leiser
        roh = ZIEL / f"{name}.roh.wav"
        with wave.open(str(roh), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((sig * 32767).astype(np.int16).tobytes())
        tmp = ZIEL / f"{name}.tmp.mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(roh), "-ac", "2", "-b:a", "128k", str(tmp)], check=True)
        roh.unlink()
        os.replace(tmp, ziel)


if __name__ == "__main__":
    main()
