import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import medien
alle = {}
for q in ["Kaspar Hauser", "Kaspar Hauser 1828", "Kaspar Hauser Ansbach", "Hofgarten Ansbach", "Kaspar Hauser Grab",
          "Kaspar Hauser Denkmal Ansbach", "Nürnberg 1830", "Kaspar Hauser Spiegelschrift", "Kaspar Hauser Brief", "Unschlittplatz Nürnberg"]:
    for k in medien.commons(q, 15):
        alle.setdefault(k["url"], dict(k, q=q))
for k in medien.artikel_bilder("Kaspar Hauser"):
    alle.setdefault(k["url"], dict(k, q="artikel"))
(pathlib.Path(__file__).parent / "work" / "hand_bilder.json").write_text(json.dumps(list(alle.values()), indent=1, ensure_ascii=False), encoding="utf-8")
for i, k in enumerate(alle.values()):
    print(i, "|", k["q"], "|", k["titel"][:70], "|", k["lizenz"], "|", k["beschreibung"][:80].replace("\n", " "))
