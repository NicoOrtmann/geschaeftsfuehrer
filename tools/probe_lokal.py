import subprocess as sp, json,base64,os,time,sys
from pathlib import Path
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding,rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
def gh(*args):return sp.check_output(['gh',*args],text=True).strip()
priv=rsa.generate_private_key(65537,3072)
der=base64.b64encode(priv.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)).decode()
names=" ".join(sys.argv[1:]) or "TryAI Echoes Orange-DE Orange-EN"
if 'test' in sys.argv:
 import stimmprobe as s
 os.environ.update(PUBLIC_DER=der,ELEVENLABS_API_KEY='mock',AUSWAHL="TryAI Echoes Orange-DE Orange-EN")
 s.el.kontingent=lambda:(30000,{})
 s.el.tagesbudget=lambda *_:(0,900)
 s.el._req=lambda *a,**k:dict(audio_base64="YQ==")
 os.chdir("_tmp")
 s.main()
 p=Path("probe.bin")
else:
 link=gh('workflow','run','stimmprobe.yml','--ref','main','-f','empfaenger='+der,'-f','auswahl='+names)
 print(link,flush=True)
 rid=link.split('/')[-1];assert rid.isdigit()
 for i in range(90):
  time.sleep(7)
  try:
   status=gh('run','view',rid,'--json','conclusion','--jq','.conclusion')
   if status=="success":break
   if status:sys.exit(status)
  except sp.CalledProcessError:continue
 else:sys.exit('timeout')
 folder=Path('_tmp')/rid
 for i in range(4):
  try:gh('run','download',rid,'-n','hoerprobe','-D',str(folder));break
  except sp.CalledProcessError:time.sleep(4)
 p=folder/'probe.bin'
raw=p.read_bytes()
key=priv.decrypt(raw[:384],padding.OAEP(padding.MGF1(hashes.SHA256()),hashes.SHA256(),None))
d=json.loads(AESGCM(key).decrypt(raw[384:396],raw[396:],None))
for name,v in d.items():
 if name=='status' or 'error' in v: print(name,v);continue
 print(name,v["name"],len(v["text"]))
 if 'test' not in sys.argv:
  (folder/(name+".mp3")).write_bytes(base64.b64decode(v.pop("audio")))
  (folder/(name+".json")).write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
