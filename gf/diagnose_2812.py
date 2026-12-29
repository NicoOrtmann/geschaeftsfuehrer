"""Nur lesend. Sieben aufeinanderfolgende Kalendertage aus lokalen GF-Protokollen."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import json
from pathlib import Path
import re
import sys

import termine

KANAELE = {"geschichte": "Echoes", "ai-tricks": "Try AI"}
SPALTEN = ("Soll", "IDs", "Erst", "Wdh", "Wdh-IDs", "Bau", "Bau nach Wdh", "Frei nach Wdh", "Test", "Fehler", "Sperre",
           "Offen", "Gemeldet", "Belegt")
GRUENDE = (
    ("LLM nicht erreichbar", "Textmodell nicht erreichbar"),
    ("Stimmprofil oder finale Tonabnahme", "Stimmprofil oder Tonabnahme"),
    ("Bild-Vorcheck", "Zu wenige Archivbilder"), ("echte Archivbilder", "Zu wenige Archivbilder"),
    ("Skript-Note None", "Skriptnote fehlt"), ("Skript-Note fehlt", "Skriptnote fehlt"),
    ("Stimmprofil fehlt", "Stimmprofil oder Tonabnahme"), ("ohne gültige Antwort", "Faktenprüfung"), ("kein Trick-Experiment", "Kein eindeutiger Gewinner"),
    ("Hook-Zeile ohne Beleg", "Einstieg ohne Beleg"), ("scheitert an Fakten", "Faktenprüfung"),
    ("Reserve ohne Freigabe", "Reserve ohne Freigabe"), ("Video-Kritiker", "Videokritik fehlt"),
    ("Hook-Mechanismus", "Einstiegsmuster"), ("Autor lieferte", "Autor ohne Variante"),
    ("60-Min-Budget", "Zeitlimit des Termins"), ("Tageslimit", "Tageslimit"),
    ("zu aehnlich", "Wiederholung"), ("Sprechertext nicht", "Demo und Text"),
    ("Demo Szene", "Demo"), ("ein Bild steht", "Bilddauer"),
)


def grund(z):
    text = str(z.get("fehler") if z["ereignis"] == "fehler" else z.get("post"))
    note = re.search(r"Skript-Note (\d+(?:\.\d+)?) < 8\b", text)
    if note and float(note[1]) < 8:
        return "Skriptnote unter 8"
    # Bis 27.12. stand die Ursache nur im Feld ausweichstimme, der Text nannte den Sammelgrund.
    if "finale Tonabnahme" in text and z.get("ausweichstimme") == "skript_note_unter_8":
        return "Skriptnote unter 8"
    return next((name for muster, name in GRUENDE if muster in text), "Sonstige")


def status(z):
    if z["ereignis"] == "fehler":
        return "Offen" if str(z.get("fehler")).startswith("Posten:") else "Fehler"
    if "sperrt" in z and type(z["sperrt"]) is not bool:
        return "Offen"
    post = str(z.get("post", "")).lower()
    if post.startswith("gepostet"):
        if z.get("sperrt") or not re.fullmatch(r"gepostet( \(.+\))?", post):
            return "Offen"
        beleg = z.get("plattform_beleg")
        if z.get("oeffentlich_bestaetigt") is True and isinstance(beleg, str) and beleg.strip():
            return "Belegt"
        return "Gemeldet"
    if z.get("sperrt") is True or "gesperrt" in post or termine.status(z) in ("gesperrt", "Limit"):
        return "Sperre"
    return "Test" if post.startswith("posten aus") else "Offen"


def lesen(pfad, luecken):
    if not pfad.is_file() or pfad.resolve() != pfad.absolute():
        luecken["Datei fehlt oder umgeleitet"] += 1
        return
    with pfad.open("rb") as f:
        for zeile in f:
            try:
                z = json.loads(zeile.decode("utf-8-sig"))
            except (ValueError, RecursionError):
                z = None
            if not isinstance(z, dict) or not isinstance(z.get("ereignis"), str):
                luecken["defekt"] += 1
            elif z["ereignis"] in ("fehler", "video"):
                yield z
            elif z["ereignis"] == "plan":
                luecken["Plan"] += 1
            elif z["ereignis"] not in ("lernen", "ueberwachung", "duplikat"):
                luecken["Format unbekannt"] += 1


def auswerten(pfad, ende):
    tage = [str(ende - timedelta(days=i)) for i in reversed(range(7))]
    plan = {tid: reserve for tag in tage for tid, reserve in termine.tagesplan(tag).items()}
    werte = {(tag, k): Counter() for tag in tage for k in KANAELE}
    luecken = {tag: Counter() for tag in tage}
    versuche, laufziel, konflikte = defaultdict(dict), {}, set()
    for tag in tage:
        info = luecken[tag]
        for z in lesen(pfad / (tag + ".jsonl"), info):
            tid, lauf, nr = z.get("termin_id"), z.get("lauf_id"), z.get("versuch")
            try:
                soll = termine.termin_id(z.get("geplant"), z.get("nische"))
            except (ValueError, TypeError, OverflowError):
                soll = None
            if (not isinstance(tid, str) or tid != soll or tid not in plan or tid[:10] != tag
                    or not isinstance(lauf, str) or not lauf.strip() or type(nr) is not int or nr < 1):
                info["ohne Zuordnung"] += 1
                konflikte.update(t for t in (tid, soll) if isinstance(t, str) and t in plan)
                continue
            alt = laufziel.setdefault(lauf, tid)
            if alt != tid:
                konflikte.update((alt, tid))
            v = versuche[tid]
            if (lauf, nr) in v:
                if v[lauf, nr] == z:
                    info["identische Dubletten"] += 1
                else:
                    konflikte.add(tid)
            else:
                v[lauf, nr] = z

    ursachen, reserve, events = Counter(), Counter(), defaultdict(Counter)
    for tid, extra in plan.items():
        tag, kanal = tid[:10], tid.split("|")[1]
        zeile = werte[tag, kanal]
        zeile["Soll"] += 1
        v = versuche[tid]
        zeile["IDs"] += bool(v)
        ausgang = "Offen"
        if tid in konflikte:
            luecken[tag]["Konflikt"] += 1
        elif v:
            erste = sum(nr == 1 for lauf, nr in v)
            zeile["Erst"] += bool(erste)
            wiederholungen = len(v) - bool(erste)
            zeile["Wdh"] += wiederholungen
            zeile["Wdh-IDs"] += bool(wiederholungen)
            luecken[tag]["Neustarts"] += max(0, erste - 1)
            fehlt = any(nr > 1 and (lauf, nr - 1) not in v for lauf, nr in v)
            if fehlt:
                luecken[tag]["Versuchslücke"] += 1
            gebaut, gruende, enden = [], set(), set()
            # Neustarts in Protokollreihenfolge, innerhalb eines Laufs nach Versuch.
            laufnr = {lauf: i for i, lauf in enumerate(dict.fromkeys(lauf for lauf, nr in v))}
            for key in sorted(v, key=lambda x: (laufnr[x[0]], x[1])):
                z = v[key]
                s = status(z)
                events[tag][z["ereignis"]] += 1
                if s in ("Sperre", "Fehler", "Offen"):
                    name = grund(z)
                    gruende.add(name)
                    events[tag][name] += 1
                if s != "Fehler":
                    enden.add(s)
                ordner = z.get("ordner")
                gebaut.append(isinstance(ordner, str) and bool(ordner.strip())
                              and (z["ereignis"] == "video" or str(z.get("fehler")).startswith("Posten:")))
            zeile["Bau"] += any(gebaut)
            gerettet = not fehlt and not gebaut[0] and any(gebaut[1:])
            zeile["Bau nach Wdh"] += gerettet
            ursachen.update(gruende)
            if not fehlt:
                if not enden:
                    ausgang = "Fehler"
                elif len(enden) == 1:
                    ausgang = enden.pop()
                elif enden == {"Gemeldet", "Belegt"}:
                    ausgang = "Belegt"
                else:
                    luecken[tag]["widersprüchliche Ausgänge"] += 1
            zeile["Frei nach Wdh"] += gerettet and ausgang in ("Test", "Gemeldet", "Belegt")
        zeile[ausgang] += 1
        if extra:
            reserve[ausgang] += 1
    return werte, reserve, luecken, ursachen, events


def bericht(pfad, ende):
    werte, reserve, infos, ursachen, nach_tag = auswerten(pfad, ende)
    events = sum(nach_tag.values(), Counter())
    gesamt = sum(werte.values(), Counter())

    def zeile(name, daten):
        return "| " + " | ".join([name] + [str(daten[k]) for k in SPALTEN]) + " |"

    def liste(daten):
        return ", ".join(f"{n} {k}" for k, n in sorted(daten.items(), key=lambda p: (-p[1], p[0])) if n)

    print(f"## Sieben Tage bis {ende} · geplante Termine in UTC")
    print("| Tag / Kanal | " + " | ".join(SPALTEN) + " |")
    print("|---" + "|---:" * len(SPALTEN) + "|")
    for (tag, k), daten in werte.items():
        print(zeile(tag + " " + KANAELE[k], daten))
    print(zeile("Summe", gesamt))
    print("\nSoll nach aktuellem Takt inkl. Echoes-Reserve. UTC aus Berliner Planzeit mit Offset und Termin-ID.")
    print("Erst = erster Versuch je Termin. Wdh enthält Neustarts. Wdh-IDs zählt betroffene Termine.")
    print("Bau = Termin mit Ordnernachweis, auch bei späterer Sperre. Bau nach Wdh = erst im Folgeversuch.")
    print("Frei nach Wdh = davon ungesperrter Test oder Postmeldung, ggf. öffentlich bestätigt.")
    print("Test bis Belegt sind disjunkte Ausgänge. Belegt verlangt positive Bestätigung und Plattformbeleg.")
    print("Offen umfasst fehlende Termine. Keine Hochrechnung, Konflikte ohne Versuchswertung.")
    print("Davon Reserve · " + ", ".join(f"{k} {v}" for k, v in reserve.items()))
    print(f"Ereignisse mit Zuordnung · {events['fehler']} Fehler, {events['video']} Videoereignisse")
    print("\nDrei häufigste Gründe je betroffenem Termin (inkl. Reserve, Mehrfachnennungen möglich)")
    for name in sorted(ursachen, key=lambda n: (-ursachen[n], n))[:3]:
        print(f"- {name} · {ursachen[name]} Termine, {events[name]} Ereignisse")
    if ursachen["Skriptnote unter 8"]:
        print("Hinweis zur Notenschranke · Historische Kennzeichen skript_note_unter_8 können auch eine fehlende Note bedeuten.")
    zuletzt = nach_tag[str(ende)]
    print(f"\n{ende} · {zuletzt['fehler']} Fehler, {zuletzt['video']} Videoereignisse")
    for k in sorted(zuletzt.keys() - {"fehler", "video"}):
        print(f"- {k} · {zuletzt[k]}")
    print("\nTageshinweise")
    for tag, info in infos.items():
        print(f"- {tag} · {liste(info) or 'kein Plan protokolliert'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bis", type=date.fromisoformat, help="letzter Kalendertag (JJJJ-MM-TT)")
    ordner = Path(__file__).resolve().parent / "log"
    ende = parser.parse_args().bis
    if not ende:
        for p in sorted(ordner.glob("????-??-??.jsonl"), reverse=True):
            try:
                ende = date.fromisoformat(p.stem)
                break
            except ValueError:
                continue
    if not ende:
        parser.error("Keine datierten Protokolle")
    bericht(ordner, ende)
