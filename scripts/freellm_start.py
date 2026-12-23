"""Startet FreeLLMAPI im GitHub-Actions-Runner (Docker), loggt ein und holt den Sammel-Key.
Schreibt FREELLMAPI_KEY (maskiert) und FREELLM_URL nach $GITHUB_ENV. Gibt nie Secret-Werte aus."""
import http.cookiejar, json, os, subprocess, sys, time, urllib.request

BASIS = "http://127.0.0.1:3001"
cfg = os.environ["FREEAPI_CONFIG_JSON"]
admin = json.loads(cfg).get("admin", {})

subprocess.run(["docker", "run", "-d", "--name", "freellmapi", "-p", "3001:3001",
                "-e", f"ENCRYPTION_KEY={os.environ['FREELLMAPI_ENCRYPTION_KEY']}",
                "-e", "FREEAPI_CONFIG_JSON", "-e", "PORT=3001",
                "ghcr.io/tashfeenahmed/freellmapi:latest"], check=True, env=os.environ)

for _ in range(90):
    try:
        urllib.request.urlopen(BASIS + "/api/auth/status", timeout=3)
        break
    except Exception:
        time.sleep(2)
else:
    subprocess.run(["docker", "logs", "--tail", "60", "freellmapi"])
    sys.exit("FreeLLMAPI startet nicht")

jar = http.cookiejar.CookieJar()
oeffner = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
r = oeffner.open(urllib.request.Request(BASIS + "/api/auth/login",
                 json.dumps({"email": admin["email"], "password": admin["password"]}).encode(),
                 {"Content-Type": "application/json"}), timeout=20)
antwort = json.load(r)
token = None
for k in ("token", "sessionToken", "accessToken"):
    if isinstance(antwort.get(k), str):
        token = antwort[k]
if not token and isinstance(antwort.get("session"), dict):
    token = antwort["session"].get("token")
kopf = {"Authorization": "Bearer " + token} if token else {}
try:
    d = json.load(oeffner.open(urllib.request.Request(BASIS + "/api/settings/api-key", headers=kopf), timeout=20))
except Exception as e:
    print("Login-Antwort hatte die Felder:", list(antwort.keys()))
    sys.exit(f"Sammel-Key nicht lesbar: {e}")
key = d["apiKey"]
print(f"::add-mask::{key}")
with open(os.environ["GITHUB_ENV"], "a") as f:
    f.write(f"FREELLMAPI_KEY={key}\nFREELLM_URL={BASIS}/v1/chat/completions\n")

# Kurzer Gesundheitscheck: welche Modelle antworten wirklich?
ok = []
for m in ["gpt-oss-120b", "auto:smart", "auto", "gemini-3.5-flash-lite"]:
    try:
        body = json.dumps({"model": m, "messages": [{"role": "user", "content": "Reply OK"}]}).encode()
        j = json.load(urllib.request.urlopen(urllib.request.Request(BASIS + "/v1/chat/completions", body,
                      {"Content-Type": "application/json", "Authorization": "Bearer " + key}), timeout=40))
        ok.append(f"{m}->{j.get('model')}")
        if m == "gemini-3.5-flash-lite" and j.get("model") == m:
            antwort = j["choices"][0]["message"].get("content")
            if isinstance(antwort, str) and antwort.strip().upper().rstrip(".!") == "OK":
                with open(os.environ["GITHUB_ENV"], "a") as f:
                    f.write("GF_FLASH_LITE_BEREIT=1\n")
    except Exception as e:
        ok.append(f"{m}: {str(e)[:40]}")
print("FreeLLMAPI laeuft. Modelle:", " | ".join(ok))
