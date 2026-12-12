import urllib.request,json,hashlib,concurrent.futures
from pathlib import Path
base='https://raw.githubusercontent.com/LineageOS/android_kernel_samsung_msm8930-common/lineage-18.1/arch/arm/mach-msm/'
paths=['rpm.c','include/mach/rpm.h','include/mach/rpm-8930.h']
def fetch(name):
 url=base+name
 try:
  data=urllib.request.urlopen(url,timeout=12).read();p=Path('work/register-reference')/('rpm-mirror-'+Path(name).name)
  if p.exists():raise ValueError('Refusing overwrite')
  p.write_bytes(data);return name,dict(url=url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
 except Exception as e:return name,dict(url=url,error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:manifest=dict(pool.map(fetch,paths))
Path('work/register-reference/rpm-mirror-manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2))
