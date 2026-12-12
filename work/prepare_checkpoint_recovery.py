import sys,json,zipfile,hashlib,time
from pathlib import Path
sys.path.insert(0,'work')
from process_health import process_alive
v=json.load(open('outputs/verification/current-storage-guard.json'));print('old_worker_alive',process_alive(v['child_pid']))
p=Path(json.load(open('outputs/checkpoints/latest.json'))['path']);z=zipfile.ZipFile(p);m=json.loads(z.read('manifest.json'));source=zipfile.ZipFile(p.with_suffix('.sources.zip'));backup=Path('work/recovery-source-20261208.zip')
if backup.exists():raise RuntimeError('Recovery archive already exists')
with zipfile.ZipFile(backup,'w',zipfile.ZIP_DEFLATED) as b:
 for n,h in m['dependencies'].items():
  path=Path(n);rel=path.relative_to(Path.cwd()).as_posix()
  if hashlib.sha256(path.read_bytes()).hexdigest()!=h:
   data=source.read(rel);assert hashlib.sha256(data).hexdigest()==h;b.writestr(rel,path.read_bytes());path.write_bytes(data);print('baseline restored',rel)
