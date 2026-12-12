"""Remove superseded checkpoint attempts and regenerable project bytecode only."""
import sys,json,zipfile,shutil,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'))
from checkpoint_codec import sha_file
from control_files import read_json,atomic_json
latest=read_json(ROOT/'outputs/checkpoints/latest.json');proof=read_json(ROOT/'outputs/verification/checkpoint-worker-restore.json')
assert proof['passed'] and proof['checkpoint']['sha256']==latest['sha256']
kept=Path(latest['path']).resolve();assert sha_file(kept)==latest['sha256']
with zipfile.ZipFile(kept) as archive:manifest=json.loads(archive.read('manifest.json'))
protected={Path(p).resolve() for p in [*manifest['dependencies'],*manifest['inputs'],str(kept)]}
candidates=[]
for path in kept.parent.glob('*.wpckpt'):
 if path.resolve()==kept:continue
 with zipfile.ZipFile(path) as archive:old=json.loads(archive.read('manifest.json'))
 if old['count']==latest['count'] and old.get('session_kind','probe')=='probe':candidates.append((path,'Superseded checkpoint attempt; replacement restored in a fresh worker'))
for path in (ROOT/'work/__pycache__').glob('*.pyc'):candidates.append((path,'Regenerable project Python bytecode'))
before=shutil.disk_usage(ROOT).free;deleted=[]
for path,reason in candidates:
 resolved=path.resolve();assert ROOT in resolved.parents and resolved not in protected
 assert resolved.is_file() and not resolved.is_symlink()
 item=dict(path=str(resolved),bytes=resolved.stat().st_size,sha256=sha_file(resolved),reason=reason)
 resolved.unlink();deleted.append(item)
result=dict(deleted=deleted,reclaimed_file_bytes=sum(i['bytes'] for i in deleted),free_before=before,free_after=shutil.disk_usage(ROOT).free,preserved_checkpoint=latest,original_firmware_and_device_backups_preserved=True)
atomic_json(ROOT/'outputs/verification/checkpoint-cleanup-20261122.json',result)
print(json.dumps({k:v for k,v in result.items() if k!='deleted'},indent=2))
