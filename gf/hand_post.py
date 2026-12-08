import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import gf, auto
for nische, name in (("ai-tricks", "2026-12-08_hoer-auf-mit-zusammenfassungen"), ("geschichte", "2026-12-08_kaspar-hauser-de")):
    o = auto.OUT / nische / name
    print(nische, gf.poste(nische, o))
