import urllib.request,base64,hashlib,json
from pathlib import Path
base='https://android.googlesource.com/kernel/msm.git/+/1505bfac7d136f7616caf083db4fb5ae27c89fee/arch/arm/mach-msm/'
out=Path('work/register-reference');manifest={}
for name in ['devices-8930.c','rpm.c','include/mach/rpm-8930.h']:
 url=base+name+'?format=TEXT'
 target=out/('rpm-reference-'+Path(name).name)
 try:
  if target.exists():data=target.read_bytes()
  else:
   data=base64.b64decode(urllib.request.urlopen(url,timeout=12).read());target.write_bytes(data)
  manifest[name]=dict(url=url,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
 except Exception as error:manifest[name]=dict(url=url,error=str(error),cached=False)
(out/'rpm-source-manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
