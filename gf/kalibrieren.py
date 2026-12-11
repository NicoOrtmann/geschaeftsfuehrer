"""S1 Kalibrierung: Video-Kritiker an den 5 besten und 5 schlechtesten Videos JE KANAL aus zahlen.json neu laufen lassen.
Rang = Views, bei Gleichstand Sehdauer (gleiche Sortierung wie lernen.rang). Die besten muessen im Schnitt klar (>= 1 Punkt)
hoeher liegen, sonst Kritiker-Prompt nachschaerfen. Woechentlich im Sonntagslauf (Workflow bericht+lernen).
Video-Datei: lokal aus gf/out (Zuordnung ueber posted.json-Hook), sonst Download der eigenen Veroeffentlichung mit yt-dlp
(nur wenn yt-dlp schon installiert ist). Kritiker antwortet nicht (z. B. 429) -> Zeile "blockiert", nichts wird umgangen.
Aufruf: python gf/kalibrieren.py
"""
import datetime, json, os, pathlib, shutil, statistics, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))
import kritiker_video, lernen, team, tryai_tricks  # noqa: E402

CI = os.environ.get("GITHUB_ACTIONS") == "true"   # oeffentliches Repo: in Actions-Logs keine Zahlen-Details


def _norm(t):
    return " ".join(str(t or "").lower().split())


def video_datei(v, posted):
    """Lokale video.mp4 zum zahlen.json-Eintrag, sonst yt-dlp-Download in gf/work/kalib/. None, wenn nicht moeglich."""
    for key, p in posted.items():
        if p.get("hook") and _norm(p["hook"]) == _norm(v.get("hook")):
            f = ROOT / key.replace("\\", "/") / "video.mp4"   # Schluessel relativ zu gf/, z. B. out/ai-tricks/<ordner>
            if f.exists():
                return f, "lokal"
    if not v.get("url") or not shutil.which("yt-dlp"):
        return None, "keine Datei (kein lokales Video, kein yt-dlp)"
    ziel = ROOT / "work" / "kalib" / f"{v['id']}.mp4"
    if not ziel.exists():
        ziel.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "mp4/best", "-o", str(ziel), v["url"]], capture_output=True, text=True)
        if r.returncode or not ziel.exists():
            return None, f"Download fehlgeschlagen: {(r.stderr or '')[:80]}"
    return ziel, "yt-dlp"


def bewerten(v, datei):
    ordner = ROOT / "work" / "kalib" / f"o_{v['id']}"
    ordner.mkdir(parents=True, exist_ok=True)
    shutil.copy(datei, ordner / "video.mp4")
    kritiker_video.LETZTER_FEHLER[0] = None
    stil = team.ECHOES_STIL if v.get("nische") == "geschichte" else None
    u = tryai_tricks.video_kritik(ordner, v.get("titel") or "video", stil=stil, nische=v.get("nische") or "ai-tricks", warten=False)
    if u and u.get("note") is not None:
        return float(u["note"]), kritiker_video.LETZTES_MODELL[0]
    f = kritiker_video.LETZTER_FEHLER[0] or ""
    return None, ("blockiert durch Kontingent (429)" if "429" in f else f"Kritiker ohne Antwort: {f[:60]}")


def main():
    zahlen = ROOT / "zahlen.json"
    if not zahlen.exists():
        print("zahlen.json fehlt - erst gf.py lernen laufen lassen")
        return 1
    if CI and not shutil.which("yt-dlp"):
        # in der Cloud gibt es weder gf/out noch yt-dlp (neues Paket nur nach Nicos ok) -> ehrlich melden statt leere Tabelle
        print("Kalibrierung uebersprungen: in Actions keine Videodateien (yt-dlp fehlt). Lokal ausfuehren: py -3.12 gf/kalibrieren.py")
        return 3
    videos = json.loads(zahlen.read_text(encoding="utf-8")).get("videos", [])
    posted = json.loads((ROOT / "posted.json").read_text(encoding="utf-8")) if (ROOT / "posted.json").exists() else {}
    tabelle = ["| Kanal | Gruppe | Rang | Views | Sehdauer s | Note | Kritiker / Status | Titel |", "|---|---|---|---|---|---|---|---|"]
    ergebnis, gesamt_ok = {}, True
    for konto in sorted({v["konto"] for v in videos}):
        liste = sorted((v for v in videos if v["konto"] == konto), key=lernen.rang, reverse=True)
        if len(liste) < 10:
            print(f"{konto}: nur {len(liste)} Videos - braucht >= 10")
            gesamt_ok = False
            continue
        noten = {"TOP": [], "FLOP": []}
        for gruppe, teil, start in (("TOP", liste[:5], 1), ("FLOP", liste[-5:], len(liste) - 4)):
            for i, v in enumerate(teil):
                datei, quelle = video_datei(v, posted)
                note, info = bewerten(v, datei) if datei else (None, quelle)
                if note is not None:
                    noten[gruppe].append(note)
                tabelle.append(f"| {konto} | {gruppe} | {start + i} | {v['views']} | {v.get('sehdauer_s')} | "
                               f"{note if note is not None else '-'} | {info} | {str(v['titel'])[:45]} |")
                if not CI:
                    print(tabelle[-1])
        if noten["TOP"] and noten["FLOP"]:
            m_top, m_flop = statistics.mean(noten["TOP"]), statistics.mean(noten["FLOP"])
            ok = m_top - m_flop >= 1.0
            ergebnis[konto] = {"top": round(m_top, 2), "flop": round(m_flop, 2), "n_top": len(noten["TOP"]),
                               "n_flop": len(noten["FLOP"]), "ok": ok}
        else:
            ergebnis[konto] = {"ok": False, "grund": "zu wenige Noten"}
        gesamt_ok = gesamt_ok and ergebnis[konto]["ok"]
    zusammen = [f"{k}: Top {e.get('top')} ({e.get('n_top')}) vs Flop {e.get('flop')} ({e.get('n_flop')}) -> "
                + ("OK" if e["ok"] else "PROBLEM: Kritiker trennt nicht - Prompt nachschaerfen") for k, e in ergebnis.items()]
    ziel = (pathlib.Path(os.environ.get("VAULT_DIR", "")) / "02 Projekte" / "00 Aktiv" / "Geschaeftsfuehrer") if CI else ROOT
    ziel.mkdir(parents=True, exist_ok=True)   # Cloud: in den privaten Vault, nicht ins oeffentliche Repo
    (ziel / "kalibrierung.json").write_text(json.dumps({"stand": f"{datetime.datetime.now():%Y-%m-%d %H:%M}", "ergebnis": ergebnis,
                                                        "tabelle": "\n".join(tabelle), "ok": gesamt_ok}, indent=1, ensure_ascii=False),
                                            encoding="utf-8")
    if not CI:
        print("\n".join(tabelle))
    print("\n".join(zusammen) if not CI else ("Kalibrierung OK" if gesamt_ok else "Kalibrierung: PROBLEM (Details im Vault)"))
    return 0 if gesamt_ok else 2


if __name__ == "__main__":
    sys.exit(main())
