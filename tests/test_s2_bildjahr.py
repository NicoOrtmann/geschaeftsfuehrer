"""S2-Tests ohne Netz: Bildjahr aus Commons-Metadaten, Ereignisjahr, Zeitfenster und Bild-Vorcheck VOR dem Skript.
Medien, Recherche, Themenwahl und Autor sind Attrappen; es wird nichts geladen, gerendert oder gepostet."""
import os, pathlib, sys, types

os.environ["ZERNIO_API_KEY"] = "ungueltig-test"
sys.stdout.reconfigure(encoding="utf-8")
GF = pathlib.Path(__file__).resolve().parent.parent / "gf"
sys.path.insert(0, str(GF))
sys.modules["lernen"] = types.SimpleNamespace(main=lambda: None)
import auto, kritiker_check, medien, team  # noqa: E402

ok_zahl = 0


def pruef(bed, text):
    global ok_zahl
    print(("  OK   " if bed else "  FAIL ") + text)
    assert bed, text
    ok_zahl += 1


def meta(datum):
    return {"DateTimeOriginal": {"value": datum}}


# ------------------------------------------------------------ Bildjahr aus Metadaten
pruef(medien._jahr(meta("1994-08-07")) == 1994, "Bildjahr: ISO-Datum -> 1994")
pruef(medien._jahr(meta('<time class="dtstart" datetime="1906-04-18">18 April 1906</time>')) == 1906, "Bildjahr: HTML-Datum -> 1906")
pruef(medien._jahr(meta("circa 1925")) == 1925, "Bildjahr: 'circa 1925' -> 1925")
pruef(medien._jahr(meta("unknown date")) is None and medien._jahr({}) is None, "Bildjahr: ohne Datum -> None (undatiert)")
pruef(medien._jahr(meta("Photo no. 123456")) is None, "Bildjahr: lange Nummer ist kein Jahr")

# ------------------------------------------------------------ Ereignisjahr
pruef(team.ereignis_jahr("The 1994 Oakville Blobs: gel rained from the sky") == 1994, "Ereignisjahr aus dem Thema")
pruef(team.ereignis_jahr("Oakville Blobs", "SOURCE: x\ntext 1890 town\n\nFACT SHEET:\n- In August 1994 gel fell\n- 1995 tests") == 1994,
      "Ereignisjahr aus dem Faktenblatt (nicht aus dem Artikeltext davor)")
pruef(team.ereignis_jahr("Mystery lights", "kein Faktenblatt") is None, "Ereignisjahr unbekannt -> None")

# ------------------------------------------------------------ Zeitfenster
pruef(team.passt_zeitlich(1994, 1994) and team.passt_zeitlich(2014, 1994), "Fenster: gleiches Jahr und +20 passen")
pruef(team.passt_zeitlich(1890, 1994) is False and team.passt_zeitlich(1906, 1994) is False,
      "Fenster: Ortsfotos 1890/1906 zu 1994 passen NICHT (Fall 12.12.)")
pruef(team.passt_zeitlich(2015, 1994) is False, "Fenster: +21 Jahre passt nicht")
pruef(team.passt_zeitlich(1642, 1518) and not team.passt_zeitlich(1900, 1518), "Fenster vor 1850: spaetere Darstellung bis +200")
pruef(team.passt_zeitlich(None, 1994) is None and team.passt_zeitlich(1994, None) is None, "Fenster: fehlendes Jahr -> None")
k = [{"url": "a", "jahr": 1994}, {"url": "b", "jahr": None}, {"url": "c", "jahr": 1890}]
pruef([x["url"] for x in team.zeit_bilder(k, 1994)] == ["a"], "Filter: nur datierte Bilder im Fenster (undatiert/falsch raus)")
pruef(team.zeit_bilder(k, None) == k, "Filter: ohne Ereignisjahr bleiben alle")

# ------------------------------------------------------------ Vorcheck in _bauen (vor dem Skript)
cfg_alt = dict(auto.NICHEN["geschichte"])
auto.NICHEN["geschichte"].update(bildquelle="commons", ki_bilder=False, render="remotion")
themen = iter(["The 1994 Oakville Blobs", "The 1977 Wow signal", "The 1561 Nuremberg sky battle", "Reserve 2001"])
quellen = {"The 1994 Oakville Blobs": "Oakville, Washington", "The 1977 Wow signal": "Wow! signal",
           "The 1561 Nuremberg sky battle": "1561 celestial phenomenon over Nuremberg", "Reserve 2001": "Reserve"}
bilder_je_quelle = {}
aufrufe = []


class AutorErreicht(Exception):
    pass


def fake_recherche(thema, nische, cfg):
    team.QUELL_TITEL = quellen[thema]
    return thema, "https://en.wikipedia.org/wiki/x", "SOURCE: x\n\nFACT SHEET:\n- fact"


def fake_autor(thema, quelle, nische, cfg):
    aufrufe.append(thema)
    raise AutorErreicht(thema)


orig = (team.themen_wahl, team.recherche_mit_ersatz, team.autor, medien.artikel_bilder, medien.commons, auto.STATE)
team.themen_wahl = lambda nische, cfg: next(themen)
team.recherche_mit_ersatz = fake_recherche
team.autor = fake_autor
medien.artikel_bilder = lambda titel, n=40: bilder_je_quelle.get(titel, [])
medien.commons = lambda suche, n=8: []
auto.STATE = pathlib.Path(os.devnull)
try:
    # Thema 1: 10 Bilder, aber 8 davon von 1890/1906 (nur 2 passend) -> verworfen; Thema 2: 7 passende -> Autor
    bilder_je_quelle["Oakville, Washington"] = ([{"url": f"o{i}", "jahr": 1890 + i} for i in range(8)]
                                                + [{"url": "o8", "jahr": 1994}, {"url": "o9", "jahr": 1995}])
    bilder_je_quelle["Wow! signal"] = [{"url": f"w{i}", "jahr": 1977 + i} for i in range(7)] + [{"url": "wx", "jahr": None}]
    try:
        team._bauen("geschichte", [])
        pruef(False, "Vorcheck: Autor haette erreicht werden muessen")
    except AutorErreicht as e:
        pruef(str(e) == "The 1977 Wow signal", "Vorcheck: Thema mit 2/10 passenden Bildern verworfen, Ersatzthema mit 7 passenden geht zum Autor")
    pruef(aufrufe == ["The 1977 Wow signal"], "Vorcheck: Autor (Skript) wurde fuer das verworfene Thema nie aufgerufen")
    pruef(team.EREIGNIS_JAHR[0] == 1977, "Vorcheck: Ereignisjahr des gewaehlten Themas gesetzt (1977)")

    # Drei Themen ohne genug passende Bilder -> harte Sperre (Slot auslassen), kein Skript
    themen = iter(["The 1994 Oakville Blobs", "The 1561 Nuremberg sky battle", "Reserve 2001"])
    bilder_je_quelle["1561 celestial phenomenon over Nuremberg"] = [{"url": f"n{i}", "jahr": 1900 + i} for i in range(9)]
    bilder_je_quelle["Reserve"] = [{"url": f"r{i}", "jahr": None} for i in range(12)]
    aufrufe.clear()
    try:
        team._bauen("geschichte", [])
        pruef(False, "Vorcheck: harte Sperre erwartet")
    except kritiker_check.HarteSperre as e:
        pruef("Bild-Vorcheck" in str(e), f"Vorcheck: 3 Themen ohne passende Bilder -> HarteSperre ({str(e)[:60]})")
    pruef(aufrufe == [], "Vorcheck: bei Sperre kein Skript geschrieben")
finally:
    team.themen_wahl, team.recherche_mit_ersatz, team.autor, medien.artikel_bilder, medien.commons, auto.STATE = orig
    auto.NICHEN["geschichte"].clear()
    auto.NICHEN["geschichte"].update(cfg_alt)

print(f"\nALLE {ok_zahl} PRUEFUNGEN BESTANDEN")
