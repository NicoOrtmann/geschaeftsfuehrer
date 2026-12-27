"""Feste Hörtexte. Keine Postfunktion, nur verschlüsselte Rückgabe."""
import base64, json, os, sys, re
from pathlib import Path
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"gf"))
import elevenlabs as el
config=json.loads((el.ROOT/"nischen.json").read_text("utf8"))
samples={
 "TryAI":(config["ai-tricks"]["elevenlabs"],"Du willst einen Film für heute Abend. Und die KI gibt dir zwanzig? Schreib dazu: Entscheide dich für genau einen."),
 "Echoes":(config["geschichte"]["elevenlabs"],"At five twelve in the morning, San Francisco woke up to an earthquake. Then the fires started."),
 "Orange-DE":(dict(name="Alexander", voice_id="kkJxCnlRCckmfFvzDW5Q",modell="eleven_v4",stability=.38,similarity=.8,style=.4,speed=1.02),"Mein erster Tag als Lieferant. Drei Kisten. Eine Straße. Was soll da schon schiefgehen? Tja. Die Stelle ist wieder frei."),
 "Orange-EN":(dict(name="Charlie",voice_id="IKne3meq5aSn9XLyUdCD",modell="eleven_v4",stability=.36,similarity=.8,style=.4,speed=1.02),"First day on the job. Three crates. One street. What could possibly go wrong? Well... they're hiring again.")}
varianten={
 "Ben-A":("TryAI",dict(stability=.26),None),
 "Ben-B":("TryAI",dict(stability=.30,style=.62,speed=1.01),
          "Du willst einen Film für heute Abend. Und die KI gibt dir ... zwanzig?! Schreib dazu: Entscheide dich für genau EINEN."),
 "David-A":("Echoes",dict(stability=.29),None),
 "David-B":("Echoes",dict(stability=.32,style=.56,speed=.97),
            "At five twelve in the morning, San Francisco woke up to an earthquake. Then ... the fires started.")}
for label,(source,settings,script) in varianten.items():
 original,line=samples[source]
 samples[label]=(dict(original,**settings),script or line)

def main():
 pub=serialization.load_der_public_key(base64.b64decode(os.environ["PUBLIC_DER"],validate=True))
 assert isinstance(pub,rsa.RSAPublicKey) and pub.key_size==3072
 key=os.urandom(32)
 wrap=pub.encrypt(key,padding.OAEP(padding.MGF1(hashes.SHA256()),hashes.SHA256(),None))
 names=list(dict.fromkeys(os.environ["AUSWAHL"].split()))
 assert names and set(names)<=set(samples)
 n=sum(len(samples[k][1]) for k in names)
 if set(names).intersection(varianten):
  assert set(names)<=set(varianten) and n<=500
 else:
  assert n<=1200
 data={}
 def done():
  nonce=os.urandom(12)
  Path("probe.bin").write_bytes(wrap+nonce+AESGCM(key).encrypt(nonce,json.dumps(data).encode(),None))
 el._key=lambda:os.environ["ELEVENLABS_API_KEY"]
 try:
  frei,sub=el.kontingent()
  heute,budget=el.tagesbudget(frei,sub)
  if frei-n<el.RESERVE or heute+n>budget:
   data["status"]="Reserve oder Tagesbudget";done();return
 except Exception as e:
  data["status"]="Kontingent: "+safe(e);done();return
 for name in names:
  c,text=samples[name]
  body=dict(text=text,model_id=c["modell"],voice_settings=dict(stability=c["stability"],similarity_boost=c["similarity"],style=c["style"],speed=c["speed"],use_speaker_boost=True))
  try:
   j=el._req("/v1/text-to-speech/"+c["voice_id"]+"/with-timestamps?output_format=mp3_44100_128",body,timeout=60)
   data[name]={"audio":j["audio_base64"],"name":c["name"],"text":text,"timing":j.get("alignment")}
  except Exception as e:
   data[name]={"error":safe(e)}
   if "401" in str(e) or "429" in str(e):break
 done()
def safe(e):
 return " ".join(re.findall(r"ElevenLabs [0-9]+|[a-z]+_[a-z_]+",str(e))[:4]) or type(e).__name__
if __name__=="__main__":main()
