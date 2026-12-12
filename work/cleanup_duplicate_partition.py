from pathlib import Path
import json,hashlib,shutil,time
root=Path.cwd().resolve();work=(root/'work').resolve();manifest=json.loads((root/'outputs/firmware-backups/manifest.json').read_text());ffu=next(x for x in manifest if x['Backup'].lower().endswith('.ffu'));source=Path(ffu['Backup']);h=hashlib.sha256()
with source.open('rb') as f:
 for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
assert h.hexdigest().lower()==ffu['SHA256'].lower()
target=(work/'lumia520-partitions/26.MainOS.ntfs').resolve();assert work in target.parents and target.is_file();assert target.stat().st_size==2370437120
assert (work/'python/lumia520.img').is_file();assert (root/'outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe').is_file()
before=shutil.disk_usage(root).free;size=target.stat().st_size;target.unlink();after=shutil.disk_usage(root).free
report=dict(verified_retained_ffu=str(source),ffu_sha256=h.hexdigest(),deleted=[dict(path=str(target),bytes=size,reason='Duplicate extracted MainOS partition; reconstructible from verified FFU')],free_before_bytes=before,free_after_bytes=after)
(root/'outputs/verification/storage-cleanup.json').write_text(json.dumps(report,indent=2));print('Removed %.2f GiB; free %.2f GiB'%(size/2**30,after/2**30))
