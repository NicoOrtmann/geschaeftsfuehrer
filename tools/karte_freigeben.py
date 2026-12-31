"""Freigabe-Hash in gf/themenkarten.json setzen. Nur auf ausdruecklichen Aufruf, nachdem Sprechtext, Caption, Fakten
und Bilder gelesen und freigegeben sind. Kein Bau und kein Workflow ruft dieses Werkzeug auf.

    py -3.12 -B tools/karte_freigeben.py <karte-id> [...]     (--alle: jede Karte mit Sprechtext)
"""
import json, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "gf"))
import themenkarten  # noqa: E402


def main(ids):
    if not ids:
        raise SystemExit(__doc__)
    daten = json.loads(themenkarten.DATEI.read_text(encoding="utf-8"))
    karten = daten["karten"] if isinstance(daten, dict) else daten
    unbekannt = set(ids) - {"--alle"} - {k["id"] for k in karten}
    if unbekannt:
        raise SystemExit(f"Unbekannte Karte: {', '.join(sorted(unbekannt))}")
    n = 0
    for k in karten:
        if ("--alle" in ids or k["id"] in ids) and themenkarten.hat_skript(k):
            k["freigabe"] = themenkarten.freigabe_hash(k)
            n += 1
    themenkarten.DATEI.write_text(json.dumps(daten, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{n} Karten freigegeben")


if __name__ == "__main__":
    main(sys.argv[1:])
