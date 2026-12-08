"""Handarbeit 08.12.: deutsches Echoes-Video 'Kaspar Hauser' - Drehbuch und Bildauswahl von Hand, Fakten aus Quellen
(Wikipedia/Britannica/idw 2024 DNA-Studie), Stimme Alexander (ElevenLabs, deutsch)."""
import datetime, json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import auto, medien, stimmen, remotion_echoes, tryai_tricks
G = pathlib.Path(__file__).parent
nische = "geschichte"
cfg = dict(auto.NICHEN[nische], _nische=nische, sprache="de", voice="de-DE-ConradNeural",
           elevenlabs={"name": "Alexander", "voice_id": "kkJxCnlRCckmfFvzDW5Q", "modell": "eleven_v4",
                       "stability": 0.45, "similarity": 0.8, "style": 0.4, "speed": 1.2},
           sprechstil="Erzähl wie ein packender Doku-Sprecher: ruhig, tief, mit Spannung und kurzen Pausen")
d = {
    "titel": "Kaspar Hauser: Das Rätsel von Nürnberg",
    "zeilen": [
        "Dieser Junge kam aus dem Nichts und starb an einem Messerstich.",
        "Nürnberg 1828: Er kann kaum laufen und kaum sprechen.",
        "Er sagt, er war jahrelang in einem dunklen Verlies.",
        "Bald heißt es: Er ist ein entführter Prinz aus Baden.",
        "1833 soll ihn ein Fremder niedergestochen haben.",
        "Zurück bleibt ein Zettel in Spiegelschrift.",
        "Drei Tage später ist er tot. Mord oder Selbstverletzung?",
        "2024 zeigt eine DNA-Studie: Er war kein Prinz.",
        "Wer war er wirklich? Schreib's in die Kommentare.",
    ],
}
# Bildplan je Zeile: Indizes in work/hand_bilder.json (von Hand ausgewaehlt)
bp = [[3, 2], [0, 12], [5], [82, 80], [46, 30], [10], [4, 45], [47, 8], [3]]
kand = json.loads((G / "work" / "hand_bilder.json").read_text(encoding="utf-8"))
ordner = auto.OUT / nische / f"{datetime.date.today():%Y-%m-%d}_kaspar-hauser-de"
ordner.mkdir(parents=True, exist_ok=True)
plan, nachweise = [], []
for i, idxs in enumerate(bp):
    bl = []
    for j, n in enumerate(idxs):
        ziel = ordner / f"b{i:02d}_{j}_hand.jpg"
        if ziel.exists() or medien.laden(kand[n]["url"], ziel):
            bl.append(ziel)
            if kand[n]["art"] == "nennung":
                nachweise.append(f"{kand[n].get('autor', 'unbekannt')} ({kand[n]['lizenz']})")
    plan.append(bl)
print("Bilder:", [len(x) for x in plan])
titel, quelle, url = medien.wikipedia("Kaspar Hauser")
woerter, art, kritik = stimmen.stimme(d["zeilen"], cfg, ordner, d["titel"])
dauer = woerter[-1][1] + 1.0
auto.ass(woerter, dauer, cfg["kanal"], cfg["akzent"], ordner / "sub.ass")
starts, idx = [], 0
for z in d["zeilen"]:
    starts.append(woerter[min(idx, len(woerter) - 1)][0]); idx += len(z.split())
starts[0] = 0.0
grenzen = starts + [dauer]
mus = medien.musik(cfg.get("musik", "geschichte"), auto.ROOT / "musik" / f"{nische}.wav", seed=len(nische))
regie_bild = [{"ki": ""} for _ in d["zeilen"]]
remotion_echoes.MAX = 4.6   # weniger Fuellbilder aus dem Pool: lieber eigenes Bild etwas laenger
R_HAND = {"hook": "AUS DEM NICHTS. ERSTOCHEN.", "jahr": 1828, "ort": "Nürnberg", "fall": "KASPAR HAUSER",
          "cta": {"frage": "Wer war Kaspar Hauser?", "a": "Hochstapler", "b": "Verbrechensopfer"}}
B_HAND = [
    {"art": "foto", "hl": ["Messerstich"]},
    {"art": "foto", "titel": "", "hl": ["laufen", "sprechen"]},
    {"art": "foto", "hl": ["Verlies"]},
    {"art": "titel", "titel": "ENTFÜHRTER PRINZ?", "unter": "Gerücht um das Haus Baden", "hl": ["Prinz"]},
    {"art": "foto", "stempel": "UNGEKLÄRT", "hl": ["Fremder"]},
    {"art": "foto", "hl": ["Spiegelschrift"]},
    {"art": "wort", "worte": ["Mord", "oder", "Selbstverletzung"], "hl": ["Mord"]},
    {"art": "titel", "titel": "DNA: KEIN PRINZ", "unter": "Studie 2024 · 99,9994 % sicher", "hl": ["Prinz"]},
    {"art": "foto", "hl": ["wirklich"]},
]
remotion_echoes.regie = lambda d_, q_, c_, n_: (dict(R_HAND, beats=B_HAND), [dict(b) for b in B_HAND])   # Regie von Hand, nicht vom LLM
meta = remotion_echoes.vorbereiten(d, woerter, grenzen, plan, regie_bild, cfg, nische, url, quelle, d["titel"])
meta["sprache"] = "de"
meta["r"].update(hook="AUS DEM NICHTS. ERSTOCHEN.", jahr=1828, ort="Nürnberg", fall="KASPAR HAUSER",
                 cta={"frage": "Wer war Kaspar Hauser?", "a": "Hochstapler", "b": "Verbrechensopfer"})
meta["echt"] = {str(p) for bl in plan for p in bl}
remotion_echoes.render(ordner, meta, meta["schnitte"], dauer, mus)
u = tryai_tricks.video_kritik(ordner, d["titel"], stil=(
    "a history/mystery channel with an intentional vintage case-file look: newspaper headlines, rubber stamps, polaroids, "
    "a map, huge slammed words and an A/B vote card at the end are PART OF THE FORMAT and are fine; judge image quality and fit, "
    "repetition of the same image, readability and pacing"), nische=nische)
cap = ("Er kam aus dem Nichts, sagte, er sei im Dunkeln aufgewachsen - und starb an einem Messerstich. "
       "Wer war Kaspar Hauser? Quellen: Wikipedia, iScience 2024.")
if nachweise:
    cap += " Bilder: Wikimedia Commons, " + "; ".join(dict.fromkeys(nachweise))
tags = "#kasparhauser #geschichte #mystery #rätsel #truecrime #deutschland #fyp"
(ordner / "caption.txt").write_text(cap + "\n" + tags + "\n", encoding="utf-8")
d.update(stimme=art, video_note=(u or {}).get("note"), quelle=url, beats=meta["roh"])
(ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ordner / "video.mp4"), "-vf", "fps=2,scale=216:384,tile=10x8",
                "-frames:v", "1", str(ordner / "raster2.jpg")])
print("ORDNER", ordner, "DAUER", round(dauer, 1), "NOTE", (u or {}).get("note"), (u or {}).get("probleme"))
