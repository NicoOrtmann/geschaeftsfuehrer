"""Lokale Produktionsproben aus einem git archive, mit isoliertem Zustand."""

import argparse
import json
import os
import pathlib
import sys
import urllib.request
from urllib.parse import urlsplit


def gesperrt(name):
    def abbrechen(*args, **kwargs):
        raise RuntimeError(f"Entwurfswache: {name}")
    return abbrechen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("commit", help="Vollständiger Commit aus der Archivdatei")
    parser.add_argument("nische", choices=("geschichte", "ai-tricks"))
    parser.add_argument("--anzahl", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--freellm", action="store_true", help="Bestehenden lokalen Gratisdienst für Text nutzen")
    args = parser.parse_args()
    root = pathlib.Path(__file__).resolve().parents[1]
    if len(args.commit) != 40 or not set(args.commit) <= set("0123456789abcdef"):
        parser.error("vollständiger Commit erforderlich")
    if (root / ".git").exists() or (root / "QUELLVERSION.txt").read_text(encoding="utf-8").strip() != args.commit:
        parser.error("nur verifiziertes Git-Archiv ausführen")
    for relativ in ("gf", "gf/out", "gf/archiv", "gf/log", "gf/state.json", "gf/posted.json", "gf/entwuerfe.json",
                    "studio", "studio/public", "studio/public/jobs", "vault"):
        pfad = root / relativ
        if pfad.resolve() != pfad:
            parser.error(f"Dateien müssen im Archiv bleiben: {relativ}")

    os.chdir(root)
    os.environ.update(GF_POSTEN="0", VAULT_DIR=str(root / "vault"), NTFY_TOPIC="", npm_config_offline="true")
    os.environ["FREELLM_URL"] = "http://127.0.0.1:31415/v1/chat/completions"
    for eintrag in ("GITHUB_ACTIONS", "GITHUB_OUTPUT"):
        os.environ.pop(eintrag, None)
    sys.path.insert(0, str(root / "gf"))
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    allow = {"en.wikipedia.org", "commons.wikimedia.org", "upload.wikimedia.org", "thumb.wikimedia.org"}
    if args.freellm:
        allow.add("127.0.0.1")

    class ErlaubteUmleitung(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if urlsplit(newurl).hostname not in allow:
                raise RuntimeError("Entwurfswache: Netzwerkziel der Umleitung")
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    oeffner = urllib.request.build_opener(ErlaubteUmleitung())

    def wache(req, *a, **k):
        host = urlsplit(req.full_url if hasattr(req, "full_url") else req).hostname
        if host not in allow:
            raise RuntimeError(f"Entwurfswache: Netzwerkziel {host}")
        return oeffner.open(req, *a, **k)

    urllib.request.urlopen = wache
    import auto
    import elevenlabs
    import gf
    import lernen
    import post
    import stimmen

    if pathlib.Path(gf.__file__).resolve().parent != root / "gf":
        raise RuntimeError("Entwurfswache: falscher Modulpfad")
    env_key = auto.env_key
    auto.env_key = lambda name: env_key(name) if args.freellm and name == "FREELLMAPI_KEY" else None
    auto._POLL_TOT[0] = True
    post.hochladen = gesperrt("Upload")
    post.api = gesperrt("Posting-API")
    gf.zustand_sichern = gesperrt("Git-Synchronisierung")
    gf._push = gesperrt("Benachrichtigung")
    elevenlabs.tts = gesperrt("ElevenLabs")
    stimmen.gemini_zeile = gesperrt("Gemini-TTS")
    lernen.main = gesperrt("Analytics")

    print(f"Git {args.commit} | GF_POSTEN=0 | {root}")
    if not args.freellm or not auto.env_key("FREELLMAPI_KEY"):
        print("Kein Textanbieter für Vollproduktion freigegeben oder eingerichtet.")
        return 2
    auto.freellm_bereit(starten=False)
    komplett = 0
    protokoll = gf.LOG / f"{gf.HEUTE}.jsonl"
    for i in range(args.anzahl):
        print(f"Entwurf {i + 1} von {args.anzahl}")
        vorher = protokoll.stat().st_size if protokoll.exists() else 0
        os.environ["GF_POSTEN"] = "0"
        gf.produziere(args.nische)
        with protokoll.open("rb") as datei:
            datei.seek(vorher)
            zeilen = [json.loads(z) for z in datei if z.strip()]
        eintrag = next((z for z in reversed(zeilen) if z.get("ereignis") == "video"), {})
        if eintrag.get("post") == "Posten aus (GF_POSTEN=0), Entwurf gemerkt":
            video = auto.OUT / args.nische / eintrag["ordner"] / "video.mp4"
            if video.is_file() and eintrag.get("qc"):
                print(f"Abgenommener lokaler Entwurf: {video}")
                komplett += 1
    return 0 if komplett == args.anzahl else 1


if __name__ == "__main__":
    sys.exit(main())
