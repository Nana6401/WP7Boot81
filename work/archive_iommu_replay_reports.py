import json,zipfile,hashlib,time
from pathlib import Path
root=Path.cwd();folder=root/'outputs/bootloader/analysis';files=sorted(folder.glob('efi-iommu-context-*.json'));target=root/'outputs/archives'/('iommu-replay-reports-'+str(time.time_ns())+'.zip');rows=[]
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
 for p in files:
  data=p.read_bytes();h=hashlib.sha256(data).hexdigest();z.writestr(p.name,data);rows.append(dict(path=str(p.resolve()),name=p.name,bytes=len(data),sha256=h))
with zipfile.ZipFile(target) as z:
 for r in rows:assert hashlib.sha256(z.read(r['name'])).hexdigest()==r['sha256']
manifest=dict(archive=str(target),verified=True,files=rows,source_bytes=sum(r['bytes'] for r in rows),archive_bytes=target.stat().st_size)
(root/'outputs/verification/iommu-replay-archive-20261208.json').write_text(json.dumps(manifest,indent=2));print({k:v for k,v in manifest.items() if k!='files'})
