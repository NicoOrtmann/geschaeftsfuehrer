"""Handarbeit 08.12.: Try-AI-Experiment echt ausfuehren (beide Prompts ueber FreeLLM), Ergebnis nach work/hand_tryai.json."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import tryai_tricks as tt
k = {
    "titel": "Hör auf, dir Zusammenfassungen schreiben zu lassen",
    "prompt_schlecht": "Fass mir die Französische Revolution für meine Geschichtsklausur zusammen.",
    "prompt_gut": ("Ich schreibe morgen eine Geschichtsklausur über die Französische Revolution. Frag mich ab: "
                   "Stell mir 5 Fragen, immer nur eine, warte auf meine Antwort und sag mir dann ehrlich, was fehlt."),
    "trick": "Frag mich ab: Stell mir 5 Fragen, immer nur eine, warte auf meine Antwort und sag mir dann ehrlich, was fehlt.",
    "schritte": ["Thema + Klausur nennen", "„Frag mich ab“ schreiben", "Antworten, Lücken sehen"],
    "hook": ["HÖR AUF", "MIT ZUSAMMEN-", "FASSUNGEN"],
}
a, b = tt.ausfuehren(k)
out = pathlib.Path(__file__).parent / "work" / "hand_tryai.json"
out.write_text(json.dumps({"k": k, "a": a, "b": b}, indent=1, ensure_ascii=False), encoding="utf-8")
print("A:", a[:600]); print("-----"); print("B:", b[:600])
