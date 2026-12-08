"""Handarbeit 08.12.: deutsches Try-AI-Video mit selbst geschriebenem Drehbuch, echten Antworten (hand_tryai.json), Kritiker."""
import datetime, json, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import auto, stimmen, tryai_tricks as tt
G = pathlib.Path(__file__).parent
ex = json.loads((G / "work" / "hand_tryai.json").read_text(encoding="utf-8"))
k, a, b = ex["k"], ex["a"], ex["b"]
nische = "ai-tricks"
cfg = dict(auto.NICHEN[nische], _nische=nische)
d = {
    "zeilen": [
        "Sag das niemals zu ChatGPT, wenn du für eine Klausur lernst.",
        "Also nicht: Fass mir die Französische Revolution zusammen.",
        "Ergebnis: 2920 Zeichen.",
        "Lesen fühlt sich nach Lernen an. Hängen bleibt wenig.",
        "Schreib stattdessen: Frag mich ab!",
        "Fünf Fragen, immer nur eine, und danach sag mir ehrlich, was fehlt.",
        "Jetzt wird die KI zum Lehrer und stellt dir Frage eins.",
        "Abfragen statt lesen. So bleibt viel mehr hängen.",
        "Funktioniert mit jedem Fach und jedem Chatbot.",
        "Probier's vor deiner nächsten Klausur. Was nimmst du?",
    ],
    "beats": [
        {"art": "hook", "hl": ["niemals"]},
        {"art": "chat_schlecht", "hl": ["zusammen"]},
        {"art": "zahl", "zahl": "2920", "zahlKlein": "ZEICHEN TEXT", "hl": ["2920"]},
        {"art": "chat_schlecht", "hl": ["wenig"], "stempel": "ZU VIEL"},
        {"art": "wort", "worte": ["Frag", "mich", "ab"], "hl": ["ab"]},
        {"art": "prompt", "hl": ["ehrlich"], "sticker": ["DER TRICK"]},
        {"art": "chat_gut", "hl": ["Lehrer"], "stempel": "VIEL BESSER"},
        {"art": "vergleich", "hl": ["hängen"]},
        {"art": "schritte", "hl": ["jedem"], "sticker": ["SO GEHT'S"]},
        {"art": "vergleich", "hl": ["Klausur"]},
    ],
    "hook_text": ["SAG DAS", "NIEMALS", "ZU CHATGPT"],
    "cta": {"frage": "Was nimmst du?", "a": "Zusammenfassung", "b": "Abfragen"},
    "caption": "Lass dich von der KI abfragen, statt Zusammenfassungen zu lesen. Prompt kopieren und vor der nächsten Klausur testen.",
}
k["hook"] = d["hook_text"]
stil = {"palette": "neon", "hook": "stapel", "uebergang": "zoom", "chat": "dunkel", "muster": "punkte", "erzaehlung": "klassisch"}
beats = tt.beats_pruefen(d, k)
ordner = auto.OUT / nische / f"{datetime.date.today():%Y-%m-%d}_hoer-auf-mit-zusammenfassungen"
ordner.mkdir(parents=True, exist_ok=True)
(ordner / "experiment.json").write_text(json.dumps({"konzept": k, "antwort_normal": a, "antwort_trick": b}, indent=1, ensure_ascii=False), encoding="utf-8")
woerter, art, stimm_kritik = stimmen.stimme(d["zeilen"], cfg, ordner, k["titel"])
dauer = woerter[-1][1] + 1.2
auto.ass(woerter, dauer, cfg["kanal"], cfg["akzent"], ordner / "sub.ass")
starts, idx = [], 0
for z in d["zeilen"]:
    starts.append(woerter[min(idx, len(woerter) - 1)][0]); idx += len(z.split())
starts[0] = 0.0
starts[1] = min(starts[1], 1.9)   # Hook-Bild nur ~2 s, dann sofort der schlechte Prompt (Kritik: 4 s gleiches Layout)
grenzen = starts + [dauer]
tt.render(ordner, k, a, b, d, beats, woerter, grenzen, dauer, stil, "de")
urteil = tt.video_kritik(ordner, k["titel"])
cap = d["caption"] + " | Antworten: echte Ausgaben eines kostenlosen KI-Modells"
(ordner / "caption.txt").write_text(cap + "\n" + " ".join(cfg["hashtags"]) + " #fyp\n", encoding="utf-8")
d.update(stil=stil, titel=k["titel"], thema=k["titel"], stimme=art, video_note=(urteil or {}).get("note"), beats=beats)
(ordner / "script.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ordner / "video.mp4"), "-vf", "fps=2,scale=216:384,tile=10x8",
                "-frames:v", "1", str(ordner / "raster2.jpg")])
print("ORDNER", ordner, "DAUER", round(dauer, 1), "NOTE", (urteil or {}).get("note"), (urteil or {}).get("probleme"))
