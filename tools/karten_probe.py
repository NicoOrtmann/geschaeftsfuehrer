"""Themenkarten lokal rendern, ohne Modelle, ohne ElevenLabs, ohne Netz: freigegebener Text der Karte,
Teststimme Windows Hedda. Zeigt Bild, Ton und Messwerte, nicht die Autorenqualitaet.

    py -3.12 -B tools/karten_probe.py <ziel> [karte-id ...]   (ohne IDs: zwei verschiedene Kategorien)
"""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "gf"))
import auto, kritiker_check, themenkarten, ton, tryai_karten  # noqa: E402

PS = r"""param($Text, $Wav)
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft Hedda Desktop'); $s.Rate = 1; $s.SetOutputToWaveFile($Wav)
$s.Speak([IO.File]::ReadAllText($Text, [Text.Encoding]::UTF8)); $s.Dispose()
"""


def teststimme(zeilen, ordner):
    """Je Zeile ein Satz; Wortzeiten anteilig innerhalb der gesprochenen Zeile (ohne die Stille am Rand)."""
    skript = ordner / "_tts.ps1"
    skript.write_text(PS, encoding="utf-8-sig")
    teile, woerter, t = [], [], 0.0
    for i, z in enumerate(zeilen):
        txt, wav = ordner / f"_z{i}.txt", ordner / f"_z{i}.wav"
        txt.write_text(z.replace("„", "").replace("“", ""), encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(skript), str(txt), str(wav)], check=True)
        x = ton.lesen(wav)
        laut = (abs(x) > 0.01).nonzero()[0]
        x = x[laut[0]:laut[-1] + 1]
        ws, dauer = z.split(), len(x) / ton.SR
        gesamt, pos = sum(len(w) + 1 for w in ws), t
        for w in ws:
            anteil = (len(w) + 1) / gesamt * dauer
            woerter.append((round(pos, 3), round(pos + anteil * 0.95, 3), w))
            pos += anteil
        teile += [x, [0.0] * int(0.55 * ton.SR)]
        t += dauer + 0.55
        txt.unlink(); wav.unlink()
    skript.unlink()
    import numpy as np
    ton.schreiben(ordner / "roh.wav", np.concatenate(teile))
    return ordner / "roh.wav", woerter


def main(ziel, ids):
    ziel = pathlib.Path(ziel).resolve()
    karten = themenkarten.laden()
    wahl_karten = [k for k in karten if k["id"] in ids] if ids else list({k["kategorie"]: k for k in karten}.values())[:2]
    frueher = []
    for k in wahl_karten:
        ordner = ziel / k["id"]
        ordner.mkdir(parents=True, exist_ok=True)
        d = {"zeilen": list(k["skript"]), "caption": k["caption"]}
        print(k["id"], "Freigabe:", themenkarten.freigegeben(k), "geschaetzt", round(tryai_karten.schaetzdauer(d["zeilen"]), 1), "s")
        sprechen, anzahl = ton.ausschreiben(d["zeilen"])
        roh, woerter = teststimme(sprechen, ordner)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(roh), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "44100",
                        str(ordner / "norm.wav")], check=True)
        wav, woerter = ton.sprechfluss(ordner / "norm.wav", woerter, ordner)
        tempo = round(ton.zeichen_je_sekunde(woerter), 1)
        woerter = ton.zurueck(woerter, d["zeilen"], anzahl)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k", str(ordner / "voice.mp3")], check=True)
        wahl = tryai_karten.look_waehlen(k, frueher, d["zeilen"][0])
        frueher.append(wahl)
        props = tryai_karten.props_bauen(ordner, k, d, woerter, woerter[-1][1] + 1.2, wahl)
        werte = tryai_karten.rendern(ordner, props, woerter, wahl)
        messung = kritiker_check.messen(ordner / "video.mp4")
        sperren = kritiker_check.code_sperren(messung, props, d, auto.NICHEN["ai-tricks"])
        (ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        print(k["id"], json.dumps({"zeichen_je_s": tempo, "dauer": messung["dauer"], "erster": messung["erster"],
                                   "laengste": messung["laengste"], "ton": werte, "sperren": sperren}, ensure_ascii=False))
        # je Szene ein Standbild aus ihrer zweiten Haelfte
        bilder = []
        for i, s in enumerate(props["szenen"]):
            png = ordner / f"szene_{i:02d}.jpg"
            t = 0.0 if i == 0 else s["s"] + 0.8 * (s["e"] - s["s"])
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(ordner / "video.mp4"), "-frames:v", "1",
                            "-vf", "scale=360:640", str(png)], check=True)
            bilder.append(png)
        spalten = 5
        reihen = (len(bilder) + spalten - 1) // spalten
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "1", "-i", str(ordner / "szene_%02d.jpg"), "-vf",
                        f"tile={spalten}x{reihen}:padding=6:color=magenta", "-frames:v", "1", str(ordner / "bogen.jpg")], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
