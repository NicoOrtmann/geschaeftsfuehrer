"""Einmal auf deinem PC ausfuehren: uebertraegt alle Keys als GitHub-Secrets ins Repo NicoOrtmann/geschaeftsfuehrer.
Zeigt nie einen Key-Wert an. Benoetigt: gh (angemeldet), den FreeLLMAPI-Export als JSON.

  py tools\\secrets_einrichten.py C:\\Pfad\\zum\\freellmapi-export.json

Was passiert:
  FREEAPI_CONFIG_JSON       Anbieter-Keys aus dem Export + ein zufaelliges Admin-Konto fuer den Cloud-Server
  FREELLMAPI_ENCRYPTION_KEY zufaellig erzeugt
  GEMINI_API_KEY            erster Google-Key aus dem Export (fuer Stimme + Hoer-Kritiker)
  ZERNIO_API_KEY, POLLINATIONS_TOKEN  aus deinen Windows-Benutzervariablen
  VAULT_TOKEN               fragt nach (GitHub fine-grained Token, nur Repo 'vault', Contents: Read and write)
"""
import getpass, json, os, secrets, subprocess, sys, winreg

REPO = "NicoOrtmann/geschaeftsfuehrer"


def setze(name, wert):
    if not wert:
        print(f"  {name}: LEER, uebersprungen")
        return
    r = subprocess.run(["gh", "secret", "set", name, "-R", REPO], input=wert, text=True, capture_output=True)
    print(f"  {name}: {'gesetzt' if r.returncode == 0 else 'FEHLER ' + r.stderr.strip()[:120]}")


def benutzervariable(n):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
            return winreg.QueryValueEx(h, n)[0]
    except OSError:
        return os.environ.get(n)


def keys_aus_export(pfad):
    roh = json.load(open(pfad, encoding="utf-8"))
    liste = roh if isinstance(roh, list) else next((v for v in roh.values() if isinstance(v, list)), [])
    keys = []
    for e in liste:
        if not isinstance(e, dict):
            continue
        plattform = e.get("platform") or e.get("provider") or e.get("platformId")
        wert = e.get("key") or e.get("apiKey") or e.get("value") or e.get("secret")
        if plattform and wert and e.get("enabled", True) is not False:
            keys.append({"platform": plattform, "key": wert, "label": e.get("label") or e.get("name") or "export"})
    if not keys:
        print("Export nicht erkannt. Felder des ersten Eintrags:", list(liste[0].keys()) if liste else "(leer)")
        sys.exit(1)
    return keys


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    keys = keys_aus_export(sys.argv[1])
    plattformen = sorted({k["platform"] for k in keys})
    print(f"{len(keys)} Anbieter-Keys gefunden: {', '.join(plattformen)}")
    config = {"admin": {"email": "gf@geschaeftsfuehrer.local", "password": secrets.token_urlsafe(24)}, "keys": keys}
    setze("FREEAPI_CONFIG_JSON", json.dumps(config))
    setze("FREELLMAPI_ENCRYPTION_KEY", secrets.token_hex(32))
    setze("GEMINI_API_KEY", next((k["key"] for k in keys if k["platform"] in ("google", "gemini", "google-ai-studio")), ""))
    setze("ZERNIO_API_KEY", benutzervariable("ZERNIO_API_KEY"))
    setze("POLLINATIONS_TOKEN", benutzervariable("POLLINATIONS_TOKEN"))
    print("\nVault-Zugang: github.com/settings/personal-access-tokens/new -> Repository access: nur 'vault',")
    print("Permissions: Contents = Read and write. Token kopieren und hier einfuegen (Eingabe bleibt unsichtbar).")
    setze("VAULT_TOKEN", getpass.getpass("VAULT_TOKEN: ").strip())
    print("\nFertig. Test: github.com/NicoOrtmann/geschaeftsfuehrer/actions -> 'Run workflow' (posten = 0).")
