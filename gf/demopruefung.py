"""Enge Gegenproben auf die zweite Originalantwort. Keine Textauszüge im Fehler."""
from decimal import Decimal
import re

from kritiker_check import HarteSperre

FERTIG = re.compile(
    r"\b(?:keine(?:rlei)? (?:lücken|platzhalter|offenen felder)|(?:versand|abschick|sende)(?:fertig|bereit)"
    r"|lückenlos\w*|(?:direkt|sofort) (?:absenden|abschicken|verschicken)|alles ausgefüllt)\b")
FELD = re.compile(
    r"\[[^\]\n]*\]|<[^>\n]*>|\{[^}\n]*\}|_{2,}|"
    r"\b(?:kundennummer|name|adresse):[ \t]*(?:\Z|\r?\n[ \t]*(?=\r?\n|\Z))|"
    r"(?:bitte|hier|noch|selbst|musst du).{0,55}"
    r"(?:ergänzen|ausfüllen|eintragen|einfügen|ersetzen|nachtragen)|"
    r"(?:trage|füge|ergänze|ersetze) (?:hier |bitte |dein)|(?:kundennummer|name|adresse) (?:fehlt|ergänzen|ausfüllen|eintragen|einfügen|ersetzen|nachtragen)")
SORTIERT = re.compile(
    r"\b(?:sortiert\w*|geordnet\w*|aufsteigend\w*|absteigend\w*|vom günstigsten zum teuersten"
    r"|vom teuersten zum günstigsten|(?:günstigste|teuerste)\w* zuerst)\b")


def preise(text):
    """Eindeutige Markdown-/Tab-/Semikolon-Tabelle, sonst Sichtprüfung."""
    zeilen = [z.strip() for z in text.splitlines() if z.strip()]
    treffer = [i for i, z in enumerate(zeilen) if "preis pro beutel" in z]
    if len(treffer) != 1:
        return None
    i = treffer[0]
    trenner = next((t for t in ("|", "\t", ";") if t in zeilen[i]), None)
    if not trenner:
        return None

    def felder(z):
        return [s.strip().strip("*").strip() for s in z.strip("|").split(trenner)]

    kopf = felder(zeilen[i])
    spalten = [j for j, s in enumerate(kopf) if re.fullmatch(r"preis pro beutel(?:\s*\(?(?:in )?(?:€|euro|eur)\)?)?", s)]
    if len(spalten) != 1:
        return None
    result = []
    for z in zeilen[i + 1:]:
        if not result and re.fullmatch(r"[-:|\s;]+", z):
            continue
        teile = felder(z)
        if len(teile) != len(kopf):
            return None
        m = re.fullmatch(r"(?:€\s*)?(\d+(?:[,.]\d{1,2})?)\s*(?:€|eur|euro)?", teile[spalten[0]])
        if not m:
            return None
        result.append(Decimal(m[1].replace(",", ".")))
    return result if len(result) >= 2 else None


def pruefen(zeilen, antwort):
    text = antwort.lower() if isinstance(antwort, str) else ""
    saetze = [str(z).lower() for z in zeilen]
    for nr, z in enumerate(saetze, 1):
        def stop(grund):
            raise HarteSperre(f"Demo Szene {nr}: {grund}")

        z = re.sub(r"\b(?:nicht|keineswegs) (?:abschickbereit|versandfertig|lückenlos|sortiert|geordnet)\b", "", z)
        if FERTIG.search(z):
            if not text.strip():
                stop("Vollständigkeit ungeprüft, Sichtprüfung")
            if FELD.search(text):
                stop("offene Felder trotz Fertigmeldung")
        if not SORTIERT.search(z):
            continue
        if not re.search(r"preis|beutel|tabelle|€|euro|günstig|teuer", text + " " + " ".join(saetze)):
            continue
        liste = preise(text)
        if liste is None:
            stop("Preisspalte ungeprüft, Sichtprüfung")
        ab = bool(re.search(r"absteigend|teuerste\w* (?:zuerst|zum)", z))
        auf = bool(re.search(r"aufsteigend|günstigste\w* (?:zuerst|zum)", z))
        if auf and ab:
            stop("Sortierrichtung ungeprüft, Sichtprüfung")
        if not ((not ab and liste == sorted(liste)) or (not auf and liste == sorted(liste, reverse=True))):
            stop("Preise widersprechen Sortierung")
