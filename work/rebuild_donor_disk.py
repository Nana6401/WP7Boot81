"""Regenerate the disposable donor disk only when explicitly invoked."""
from pathlib import Path
import json,hashlib,shutil,subprocess,sys
root=next(p for p in Path(__file__).resolve().parents if (p/'outputs/firmware-backups/manifest.json').is_file())
manifest=json.loads((root/'outputs/firmware-backups/manifest.json').read_text());entry=next(x for x in manifest if x['Backup'].lower().endswith('.ffu'))
source=root/'outputs/firmware-backups'/Path(entry['Backup']).name
target=(root/'work/python/lumia520.img').resolve();assert (root/'work').resolve() in target.parents
if target.exists():raise SystemExit('Donor disk already exists; no overwrite performed.')
expected=7759462400
if shutil.disk_usage(root).free<expected+256*1024*1024:raise SystemExit('Rebuild needs about 7.5 GiB of free disk space.')
h=hashlib.sha256()
with source.open('rb') as f:
 for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
if h.hexdigest().lower()!=entry['SHA256'].lower():raise SystemExit('Retained FFU hash does not match backup manifest.')
target.parent.mkdir(exist_ok=True);log=target.parent/'rebuild-donor.log'
with log.open('w') as out:subprocess.run([sys.executable,str(root/'work/ffu-tools/ffu2img.py'),str(source),str(target)],cwd=target.parent,stdout=out,stderr=subprocess.STDOUT,check=True)
if target.stat().st_size!=expected:raise SystemExit('Reconstructed length differs; inspect '+str(log))
print('Rebuilt '+str(target))
