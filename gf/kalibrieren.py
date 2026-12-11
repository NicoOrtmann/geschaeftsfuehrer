"""S1 Kalibrierung: Kritiker an den 5 besten und 5 schlechtesten Videos aus zahlen.json testen.
Die besten muessen im Schnitt klar hoeher liegen, sonst Kritiker-Prompt nachschaerfen.
Aufruf: python gf/kalibrieren.py [--out tabelle.md]
Wird woechentlich im Sonntagslauf wiederholt (Workflow bericht+lernen).
"""
import json, pathlib, statistics, sys, datetime

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))


def main():
    zahlen = ROOT / "zahlen.json"
    if not zahlen.exists():
        print("zahlen.json fehlt - erst gf.py lernen laufen lassen")
        return 1
    z = json.loads(zahlen.read_text(encoding="utf-8"))
    videos = [v for v in z.get("videos", []) if v.get("eigen") and (v.get("halt_3s") is not None or v.get("views", 0) >= 50)]
    if len(videos) < 10:
        print(f"Nur {len(videos)} reife Videos - Kalibrierung braucht >= 10")
        return 1

    def punkte(v):
        return (v.get("halt_3s") or 0) * 0.6 + min((v.get("like_quote") or 0) * 10, 1) * 0.3 \
            + min((v.get("sehdauer_s") or 0) / max(v.get("dauer_s") or 1, 1), 1) * 0.1

    sortiert = sorted(videos, key=punkte, reverse=True)
    beste, schlimmste = sortiert[:5], sortiert[-5:]

    import tryai_tricks, kritiker_video
    import auto as auto_mod
    tabelle = ["| Video | Views | Halt 3s | Kritiker-Note |", "|---|---|---|---|"]
    noten_top, noten_flop = [], []

    def kritisieren(v):
        """Beste Note aus den verfuegbaren Kritiker-Diensten holen."""
        ordner = None
        for p in (ROOT / "out").glob(f"*/{v.get('datum', '')}*/"):
            if p.is_dir() and (p / "video.mp4").exists():
                ordner = p
                break
        if not ordner:
            return None
        u = tryai_tricks.video_kritik(ordner, v.get("titel") or "video")
        return float(u["note"]) if u and u.get("note") is not None else None

    for label, gruppe, sammel in (("TOP", beste, noten_top), ("FLOP", schlimmste, noten_flop)):
        print(f"--- {label} ---")
        for v in gruppe:
            note = kritisieren(v)
            if note is not None:
                sammel.append(note)
            tabelle.append(f"| {label}: {v['titel'][:50]} | {v.get('views')} | "
                           f"{round((v.get('halt_3s') or 0) * 100)}% | {note if note is not None else '-'} |")
            print(f"  {v['titel'][:60]}: views={v.get('views')} -> Note {note}")

    if noten_top and noten_flop:
        m_top, m_flop = statistics.mean(noten_top), statistics.mean(noten_flop)
        ok = m_top - m_flop >= 1.0
        urteil = ("OK: beste Videos klar hoeher bewertet" if ok
                  else "PROBLEM: Kritiker unterscheidet nicht sauber - Prompt nachschaerfen")
        tabelle += ["", f"Beste (Schnitt): {m_top:.1f}", f"Schlechteste (Schnitt): {m_flop:.1f}",
                    f"Abstand: {m_top - m_flop:.1f} -> **{urteil}**"]
        print(f"\nBeste: {m_top:.1f} | Schlechteste: {m_flop:.1f} | {urteil}")
    else:
        tabelle.append("\nKalibrierung unvollstaendig: Kritiker nicht erreichbar.")
        print("Kalibrierung unvollstaendig")
        ok = False

    out = ROOT / "kalibrierung.json"
    out.write_text(json.dumps({"stand": f"{datetime.datetime.now():%Y-%m-%d %H:%M}",
                               "tabelle": "\n".join(tabelle),
                               "ok": ok}, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(tabelle))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())