"""Audited cleanup confined to this chat's workspace; preserve machine state."""
import sys,json,hashlib,zipfile,time,re,os,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'))
from control_files import read_json,atomic_json
from checkpoint_codec import sha_file

def digest(data):return hashlib.sha256(data).hexdigest()
def semantic(obj):return digest(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
latest=read_json(ROOT/'outputs/checkpoints/latest.json');checkpoint=Path(latest['path']).resolve()
assert sha_file(checkpoint)==latest['sha256']
with zipfile.ZipFile(checkpoint) as z:manifest=json.loads(z.read('manifest.json'))
protected={Path(p).resolve() for p in [*manifest['dependencies'],*manifest['inputs'],str(checkpoint)]}
guard=read_json(ROOT/'outputs/verification/current-storage-guard.json')
control=Path(guard['live_control_directory']);status=read_json(control/'status.json')
assert status['state']=='paused'
referenced={status.get('last_report'),guard.get('report_name')}
# Keep paths used by code or handoff documentation available as loose files.
sources=list((ROOT/'work').glob('*.py'))+list((ROOT/'outputs').rglob('*.md'))
for source in sources:
 referenced.update(re.findall(r'[A-Za-z0-9][A-Za-z0-9_.-]*\.json',source.read_text(errors='replace')))
analysis=ROOT/'outputs/bootloader/analysis';reports={};archive_files=[]
for p in analysis.glob('*.json'):
 try:obj=json.loads(p.read_text(encoding='utf-8-sig'))
 except (ValueError,OSError):continue
 reports.setdefault(semantic(obj),p)
 if p.name not in referenced and p.stat().st_size>256*1024 and p.resolve() not in protected:archive_files.append(p)
duplicates=[]
for p in (ROOT/'work').glob('*.log'):
 try:match=reports.get(semantic(json.loads(p.read_text(encoding='utf-8-sig'))))
 except (ValueError,OSError):continue
 if match:duplicates.append((p,'Exact JSON-content duplicate of '+str(match.relative_to(ROOT))))
before=shutil.disk_usage(ROOT).free;tag=str(time.time_ns());out=ROOT/'outputs/verification';archive=out/('historical-reports-'+tag+'.zip');deleted=[];archived=[]
if archive_files:
 temporary=archive.with_suffix('.partial')
 with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for p in archive_files:
   data=p.read_bytes();name=p.relative_to(ROOT).as_posix();z.writestr(name,data)
   archived.append(dict(path=str(p.resolve()),entry=name,bytes=len(data),sha256=digest(data)))
  z.writestr('archive-index.json',json.dumps(archived,indent=2))
 with temporary.open('rb+') as f:os.fsync(f.fileno())
 with zipfile.ZipFile(temporary) as z:
  assert z.testzip() is None
  for item in archived:assert digest(z.read(item['entry']))==item['sha256']
 temporary.replace(archive)
 for item in archived:
  p=Path(item['path']);assert ROOT in p.parents and p not in protected
  assert sha_file(p)==item['sha256'];p.unlink()
  deleted.append(dict(**item,reason='Loose historical report replaced by verified lossless archive'))
for path,reason in duplicates:
 p=path.resolve();assert ROOT in p.parents and p not in protected and not path.is_symlink()
 item=dict(path=str(p),bytes=p.stat().st_size,sha256=sha_file(p),reason=reason);p.unlink();deleted.append(item)
# Local project bytecode only; no third-party package trees are modified.
for p in (ROOT/'work/__pycache__').glob('*.pyc'):
 p=p.resolve();assert ROOT in p.parents and p not in protected
 item=dict(path=str(p),bytes=p.stat().st_size,sha256=sha_file(p),reason='Regenerable project bytecode');p.unlink();deleted.append(item)
assert sha_file(checkpoint)==latest['sha256']
result=dict(workspace=str(ROOT),deleted=deleted,archive=str(archive) if archived else None,archive_bytes=archive.stat().st_size if archived else 0,archived_reports=len(archived),duplicate_logs=len(duplicates),removed_file_bytes=sum(x['bytes'] for x in deleted),free_before=before,free_after=shutil.disk_usage(ROOT).free,checkpoint_sha256=latest['sha256'],firmware_backups_preserved=True)
result['net_reclaimed_bytes']=result['removed_file_bytes']-result['archive_bytes']
atomic_json(out/('chat-history-cleanup-'+tag+'.json'),result)
print(json.dumps({k:v for k,v in result.items() if k!='deleted'},indent=2),flush=True)
