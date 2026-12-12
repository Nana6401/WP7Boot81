import sys,json,zipfile,hashlib
from pathlib import Path
sys.path.insert(0,'work')
from control_files import atomic_json
root=Path.cwd();p=root/'outputs/checkpoints/checkpoint-003628008506-1796712386647185600.wpckpt';expected='c63479134cfd8757da9f868874bfdd293102168f98aa37e519cca9fa93014323';assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
with zipfile.ZipFile(p) as z:m=json.loads(z.read('manifest.json'))
backup=root/'work/recovery-source-3750m-20261208.zip';assert not backup.exists()
with zipfile.ZipFile(p.with_suffix('.sources.zip')) as source,zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as b:
 for n,h in m['dependencies'].items():
  path=Path(n);rel=path.relative_to(root).as_posix()
  if hashlib.sha256(path.read_bytes()).hexdigest()!=h:
   data=source.read(rel);assert hashlib.sha256(data).hexdigest()==h;b.writestr(rel,path.read_bytes());path.write_bytes(data);print('baseline',rel)
atomic_json(root/'outputs/checkpoints/latest.json',dict(path=str(p),bytes=p.stat().st_size,sha256=expected,count=m['count'],reason='Replaying before SLIMbus BAM initialization; failed-state checkpoint preserved separately'))
