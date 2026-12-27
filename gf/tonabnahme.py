"""Teilprüfung vor Upload. Die Freigabeliste ist getrennt von den Renderjobs."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess

REGISTER = Path(__file__).resolve().parents[1] / "tonabnahmen.lokal.json"
MOTOREN = {"elevenlabs", "gemini", "kokoro", "edge"}


def profil(motor, cfg):
    name = {"elevenlabs": (cfg.get("elevenlabs") or {}).get("voice_id"),
            "gemini": cfg.get("gemini_stimme", "Charon"),
            "kokoro": cfg.get("kokoro_stimme", "bm_george"),
            "edge": cfg.get("voice", "en-GB-RyanNeural")}.get(motor)
    if isinstance(name, str) and name.strip():
        if motor == "elevenlabs":
            settings = cfg["elevenlabs"]
            name = json.dumps([name] + [settings.get(k) for k in
                              ("modell", "stability", "similarity", "style", "speed")])
        return hashlib.sha256(f"{motor}:{name}".encode()).hexdigest()


def tonspur(pfad):
    """Eingebetteten Ton tatsächlich dekodieren. Kein Zugriff auf externe Referenzen."""
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-protocol_whitelist", "file", "-f", "mov",
                          "-i", str(pfad), "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "pipe:1"], capture_output=True, timeout=60, check=True).stdout
    if not pcm or not any(pcm):
        raise ValueError("Ton fehlt")
    return hashlib.sha256(pcm).hexdigest()


def geprueft(ordner, nische):
    """Nur die unveränderlichen Bytes des tatsächlich geprüften Videos weitergeben."""
    try:
        s = json.loads((ordner / "script.json").read_text(encoding="utf-8"))
        motor = s.get("stimme")
        if (motor not in MOTOREN or motor != s.get("soll_motor") or s.get("ausweichstimme")
                or not s.get("stimmprofil") or s["stimmprofil"] != s.get("soll_profil")):
            return None
        video = (ordner / "video.mp4").read_bytes()
        audio = (ordner / "voice.mp3").read_bytes()
        if not audio or not video:
            return None
        sha = hashlib.sha256(video).hexdigest()
        beleg = json.loads(REGISTER.read_text(encoding="utf-8"))[sha]
        if (beleg.get("abgenommen") is not True or beleg["kanal"] != nische
                or beleg["motor"] != motor or beleg["profil"] != s["stimmprofil"]
                or beleg["stimme_sha256"] != hashlib.sha256(audio).hexdigest()
                or not datetime.fromisoformat(beleg["zeit"]).tzinfo
                or not all(isinstance(beleg[k], str) and beleg[k].strip() for k in
                           ("stimmprobe", "pausen", "untertitel", "demo_oder_bildquelle", "schluss"))
                or beleg["ton_sha256"] != tonspur(ordner / "video.mp4")
                or video != (ordner / "video.mp4").read_bytes()):
            return None
        return video
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        return None


def automatisch(ordner, nische, cfg):
    """Nur regulärer Takt. Technische Abnahme ohne fingierten persönlichen Hörbeleg."""
    try:
        s = json.loads((ordner / "script.json").read_text(encoding="utf-8"))
        motor = "elevenlabs" if cfg.get("elevenlabs") else "gemini"
        erwartet = profil(motor, cfg)
        if (not erwartet or s.get("ausweichstimme") or motor != s.get("soll_motor")
                or motor != s.get("stimme") or erwartet != s.get("soll_profil")
                or erwartet != s.get("stimmprofil") or not s.get("zeilen")
                or not cfg.get("mindestnote", 8) <= float(s["video_note"]) <= 10
                or not 8 <= float(s["skript_note"]) <= 10
                or (ordner / "SPERREN").exists()):
            return None
        if nische == "geschichte":
            if not s.get("quelle") or not s.get("hook_beleg"):
                return None
        elif nische != "ai-tricks":
            return None
        video = (ordner / "video.mp4").read_bytes()
        import numpy as np
        def pegel(datei, formatname):
            pcm = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-protocol_whitelist", "file",
                                  "-f", formatname, "-i", str(datei), "-map", "0:a:0", "-ac", "1",
                                  "-ar", "8000", "-f", "s16le", "pipe:1"],
                                 capture_output=True, timeout=60, check=True).stdout
            samples = np.frombuffer(pcm, dtype="<i2").astype(float)
            if len(samples) < 8000 or np.count_nonzero(np.abs(samples) > 160) < len(samples) // 20:
                raise ValueError("Ton fehlt oder zu leise")
            return samples
        stimme = pegel(ordner / "voice.mp3", "mp3")
        ton = pegel(ordner / "video.mp4", "mov")
        if len(ton) + 2000 < len(stimme) or video != (ordner / "video.mp4").read_bytes():
            return None
        # Zeitversatz durch Kodierung zulassen. Musik ohne Sprachaufnahme reicht nicht.
        n = 1 << (len(ton) + len(stimme) - 1).bit_length()
        kreuz = np.fft.irfft(np.fft.rfft(ton, n) * np.fft.rfft(stimme, n).conj(), n)
        spitze = max(kreuz[:2001].max(), kreuz[-2000:].max())
        if spitze < 0.25 * np.linalg.norm(ton) * np.linalg.norm(stimme):
            return None
        return video
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        return None
