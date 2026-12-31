"""Separate Kopie mit leeren Zustandsdateien, Testbildern und Netz-/Prozesssperre."""
import json
import os
from pathlib import Path
import shutil
import site
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
basis = root / "_tmp"
basis.mkdir(exist_ok=True)
if basis.resolve() != basis:
    raise SystemExit("Unerwartete Umleitung")
ziel = Path(tempfile.mkdtemp(dir=basis, prefix="reg-"))
print(ziel, flush=True)
env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "COMSPEC") if k in os.environ}
# Unter Windows fehlt im bereinigten Prozess APPDATA. Installierte Pakete
# (tzdata, Pillow) explizit finden, ohne Benutzerumgebung oder .pth zu laden.
env.update(PYTHONPATH=os.pathsep.join((str(ziel), site.getusersitepackages())), PYTHONNOUSERSITE="1",
           PYTHONUTF8="1", TEMP=str(ziel), TMP=str(ziel), HOME=str(ziel),
           GF_POSTEN="0", VAULT_DIR=str(ziel / "testvault"), ZERNIO_API_KEY="test", GITHUB_ACTIONS="false")
musterliste = ["gf/*.py", "gf/vorbilder/*.json", "gf/nischen.json", "gf/looks.json", "gf/musik_pool.json", "gf/themenkarten.json", "tests/*.py",
               ".github/workflows/*.yml", "docs/*.diff", "studio/src/**/*.ts*", "gf/*.md"]
if {"s3_looks", "s3_render_props"}.intersection(sys.argv[1:]):
    musterliste.extend(["studio/public/musik_el/*.mp3", "studio/public/sfx_el/*/*.mp3"])
for muster in musterliste:
    for file in root.glob(muster):
        if file.resolve() != file:
            raise SystemExit("Unerwartete Umleitung")
        p = ziel / file.relative_to(root)
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, p)
(ziel / "studio/public/jobs").mkdir(parents=True)
(ziel / "gf/posted.json").write_text("{}")
(ziel / "gf/konten.json").write_text(json.dumps({
    "neu": {"aktiv": True, "nischen": ["geschichte"], "accountId": "fake", "max_pro_tag": 3},
    "tryai": {"aktiv": True, "nischen": ["ai-tricks"], "accountId": "fake", "max_pro_tag": 4}}))
(ziel / "sitecustomize.py").write_text('''
import sys, os
def guard(event, args):
    if event in ("socket.connect","socket.bind","socket.getaddrinfo","socket.sendto","os.system","os.startfile"):
        raise PermissionError("offline")
    if event == "winreg.OpenKey" and "environment" in str(args[1]).lower():
        raise FileNotFoundError("offline")
    if event == "subprocess.Popen":
        app = os.path.basename(args[0] or args[1].split()[0].strip(chr(34))).lower().removesuffix(".exe")
        if app not in {"ffmpeg", "ffprobe"} or "://" in str(args[1]):
            raise PermissionError("offline: " + app)
sys.addaudithook(guard)
sys.offline_guard = True
''')
def run(args):
    # Verschwindet die Testkopie während eines längeren Laufs, darf kein
    # weiterer Python-Prozess ohne die Prozess- und Netzsperre starten.
    if not (ziel / "sitecustomize.py").is_file() or not (ziel / "tests").is_dir():
        raise SystemExit("Isolierte Prüfkopie fehlt, Lauf abgebrochen")
    print(">", *args, flush=True)
    return subprocess.run([sys.executable, "-B", *args], env=env, cwd=ziel).returncode
if run(["-c", "import sys, pathlib; assert sys.offline_guard; "
        "sys.path.insert(0, 'gf'); import team, auto, gf, stimmen, tryai_tricks; "
        "assert all(pathlib.Path(m.__file__).parent == pathlib.Path.cwd() / 'gf' "
        "for m in (team, auto, gf, stimmen, tryai_tricks))"]):
    raise SystemExit("Keine Netzsperre")
for i, farbe in enumerate(["black", "white", "gray"]):
    ordner = ziel / f"gf/out/fixture/{i}"
    if i == 2:
        ordner = ordner.with_name("spanisch-lernplan-synthetisch")
    ordner.mkdir(parents=True)
    filter_ = ["drawbox=x=0:y=0:w=190:h=640:c=white:t=fill", "drawbox=x=0:y=0:w=190:h=640:c=black:t=fill",
               "drawbox=x=0:y=0:w=90:h=640:c=white:t=fill,drawbox=x=200:y=0:w=70:h=640:c=white:t=fill"][i]
    if i == 2:
        filter_ += ",negate=enable='between(t,2.2,12.19)+between(t,25.8,32.19)'"
        props = {"dauer": 35, "woerter": [{"s": j/4, "e": (j+1)/4, "t": "Probe"} for j in range(140)],
                 "szenen": [{"s": x, "e": y, "art": "titel", "zeile1": "PROBE"}
                            for x, y in [(0, 2.2), (2.2, 12.2), (12.2, 25.8), (25.8, 32.2)]]}
        (ordner / "props.json").write_text(json.dumps(props))
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=450",
                        "-t", "35", str(ordner / "voice.mp3")], check=True, env=env)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={farbe}:size=360x640:rate=10",
                    "-f", "lavfi", "-i", "sine=frequency=450", "-t", "35", "-vf", filter_, "-c:v",
                    "libx264", "-threads", "2", str(ordner / "video.mp4")], check=True, env=env)
rc = 0
for name in sys.argv[1:] or ["termine", "stimme", "demopruefung", "s1_offline"]:
    if name not in ("altvertrag", "vorprobe") and name not in {
        p.stem.removeprefix("test_") for p in (ziel / "tests").glob("test_*.py")
    }:
        raise SystemExit("Unbekannte oder fehlende Testgruppe: " + name)
    if name == "altvertrag":
        shutil.copyfile(root / "tools/altvertrag.py", ziel / "altvertrag.py")
        status = run(["altvertrag.py"])
    elif name == "vorprobe":
        shutil.copyfile(root / "_tmp/vorprobe.py", ziel / "vorprobe.py")
        status = run(["vorprobe.py"])
    elif name in ("s1_offline", "s2_bildjahr"):
        status = run([f"tests/test_{name}.py"])
    else:
        status = run(["-m", "unittest", "discover", "-s", "tests", "-p", f"test_{name}.py", "-v"])
    print(name, "EXIT", status, flush=True)
    rc |= status
raise SystemExit(rc)
