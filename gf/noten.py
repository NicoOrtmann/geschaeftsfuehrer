"""Die eine Stelle für die Frage, ob eine Skript- oder Video-Note sperrt.
Nico 12.12.: Die Note sperrt nicht, solange der Kritiker gut und schlecht nicht trennt. Erst nischen.json
"noten_sperre_aktiv" (Kalibrierung) macht sie zur Sperre. Bis dahin wird sie nur protokolliert und gemeldet."""


def mindest(cfg):
    return cfg.get("mindestnote", 8)


def genuegt(note, cfg):
    try:
        return mindest(cfg) <= float(note) <= 10
    except (TypeError, ValueError, OverflowError):
        return False


def pflicht(cfg):
    return cfg.get("noten_sperre_aktiv") is True


def sperrt(note, cfg):
    return pflicht(cfg) and not genuegt(note, cfg)
