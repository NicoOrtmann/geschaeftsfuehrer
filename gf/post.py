"""Auto-Poster: nimmt das aelteste QC-OK-Video je Konto und postet es ueber Zernio (zernio.com) auf TikTok.
Key: Benutzer-Umgebungsvariable ZERNIO_API_KEY (setzt Nico selbst, steht nie in Dateien).
Aufruf: py -3.12 post.py run   |   py -3.12 post.py konten   |   py -3.12 post.py status
"""
import json, os, sys, pathlib, datetime, urllib.request, urllib.error

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "out"
KONTEN = json.loads((ROOT / "konten.json").read_text(encoding="utf-8"))
POSTED = ROOT / "posted.json"
LOG = ROOT / "post.log"
BASE = "https://zernio.com/api/v1"


def log(msg):
    zeile = f"{datetime.datetime.now():%Y-%m-%d %H:%M} {msg}"
    print(zeile, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(zeile + "\n")


def key():
    k = os.environ.get("ZERNIO_API_KEY")
    if not k and os.name == "nt":  # Aufgabenplanung erbt Benutzer-Variablen nicht immer -> Registry lesen
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = winreg.QueryValueEx(h, "ZERNIO_API_KEY")[0]
        except OSError:
            k = None
    if not k:
        raise SystemExit("ZERNIO_API_KEY fehlt (Benutzer-Umgebungsvariable setzen)")
    return k


def api(methode, pfad, daten=None):
    req = urllib.request.Request(BASE + pfad, method=methode,
                                 data=json.dumps(daten).encode() if daten is not None else None,
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json",
                                          "User-Agent": "auto-shorts/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt.strip() else {})
    except urllib.error.HTTPError as e:
        return e.code, {"fehler": e.read().decode(errors="replace")[:600]}


def hochladen(video: bytes):
    st, d = api("POST", "/media/presign", {"filename": "video.mp4", "contentType": "video/mp4",
                                            "size": len(video)})
    if st != 200:
        raise RuntimeError(f"presign {st}: {d}")
    req = urllib.request.Request(d["uploadUrl"], data=video, method="PUT",
                                 headers={"Content-Type": "video/mp4"})
    with urllib.request.urlopen(req, timeout=300) as r:
        if r.status not in (200, 201):
            raise RuntimeError(f"PUT {r.status}")
    return d["publicUrl"]


def naechstes(konto, posted):
    """Aeltestes QC-OK-Video aus den Nischen des Kontos, das noch nicht gepostet wurde."""
    kandidaten = []
    for n in konto["nischen"]:
        for q in (OUT / n).glob("*/qc.json"):
            ordner = q.parent
            if str(ordner) in posted:
                continue
            if json.loads(q.read_text(encoding="utf-8")).get("ok") and not (ordner / "SPERREN").exists():
                kandidaten.append(ordner)
    return sorted(kandidaten, key=lambda p: p.stat().st_mtime)[0] if kandidaten else None


def run():
    if os.environ.get("GF_POSTEN") != "1":
        return
    posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else {}
    heute = f"{datetime.date.today()}"
    for name, konto in KONTEN.items():
        if not konto.get("aktiv") or not konto.get("accountId"):
            log(f"[{name}] uebersprungen (nicht aktiv / keine accountId)")
            continue
        schon = sum(1 for v in posted.values() if v["konto"] == name and v["zeit"].startswith(heute))
        if schon >= konto.get("max_pro_tag", 3):
            log(f"[{name}] Tageslimit {konto.get('max_pro_tag', 3)} erreicht")
            continue
        ordner = naechstes(konto, posted)
        if not ordner:
            log(f"[{name}] keine freigegebenen Videos in der Queue")
            continue
        caption = " ".join((ordner / "caption.txt").read_text(encoding="utf-8").split())
        try:
            import tonabnahme
            video = tonabnahme.geprueft(ordner, ordner.parent.name)
            if video is None:
                log(f"[{name}] gesperrt (Stimmprofil oder finale Tonabnahme)")
                continue
            url = hochladen(video)
            body = {"content": caption, "mediaItems": [{"type": "video", "url": url}],
                    "platforms": [{"platform": "tiktok", "accountId": konto["accountId"]}],
                    "tiktokSettings": {"privacy_level": konto.get("privacy", "PUBLIC_TO_EVERYONE"),
                                       "allow_comment": True, "allow_duet": True, "allow_stitch": True,
                                       "content_preview_confirmed": True, "express_consent_given": True,
                                       "is_aigc": True},
                    "publishNow": True}
            st, d = api("POST", "/posts", body)
            if st not in (200, 201, 202):
                raise RuntimeError(f"post {st}: {d}")
            posted[str(ordner)] = {"konto": name, "zeit": datetime.datetime.now().isoformat(timespec="minutes"),
                                   "antwort": {k: v for k, v in {**d, **(d.get("post") or {})}.items() if k in ("_id", "id", "status", "jobId")}}
            POSTED.write_text(json.dumps(posted, indent=1, ensure_ascii=False), encoding="utf-8")
            log(f"[{name}] GEPOSTET {ordner.name} -> {st}")
        except Exception as e:
            log(f"[{name}] FEHLER {ordner.name}: {e}")


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "run":
        run()
    elif a[0] == "konten":
        st, d = api("GET", "/accounts")
        print(st, json.dumps(d, indent=1, ensure_ascii=False)[:3000])
    else:
        posted = json.loads(POSTED.read_text(encoding="utf-8")) if POSTED.exists() else {}
        for name, k in KONTEN.items():
            offen = 0
            for n in k["nischen"]:
                for q in (OUT / n).glob("*/qc.json"):
                    if str(q.parent) not in posted and json.loads(q.read_text(encoding="utf-8")).get("ok"):
                        offen += 1
            print(f"{name}: aktiv={k.get('aktiv')} accountId={'ja' if k.get('accountId') else 'FEHLT'} "
                  f"Queue={offen} gepostet={sum(1 for v in posted.values() if v['konto'] == name)}")
