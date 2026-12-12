from pathlib import Path
import json,hashlib,shutil
root=Path.cwd().resolve();work=(root/'work').resolve();report_path=root/'outputs/verification/storage-cleanup.json';report=json.loads(report_path.read_text());ffu=Path(report['verified_retained_ffu']);assert ffu.is_file() and ffu.stat().st_size==1674575872
assert (root/'outputs/device-backup/lumia800-full-disk.img').stat().st_size==15938355200
assert (root/'outputs/firmware-backups/os-new.nb').stat().st_size==384663552
items=[('python/lumia520.img',7759462400,'Disposable FFU-derived donor disk; rebuild script retained'),('wdfcoinstaller.msi',None,'Unused installer downloaded during tool investigation')]
for relative,expected,reason in items:
 target=(work/relative).resolve();assert work in target.parents
 if not target.is_file():continue
 size=target.stat().st_size
 if expected is not None:assert size==expected
 target.unlink();report['deleted'].append(dict(path=str(target),bytes=size,reason=reason))
report['free_after_bytes']=shutil.disk_usage(root).free;report['deleted_total_bytes']=sum(x['bytes'] for x in report['deleted']);report['rebuild_script']='work/rebuild_donor_disk.py';report['converter_sha256']=hashlib.sha256((work/'ffu-tools/ffu2img.py').read_bytes()).hexdigest();report_path.write_text(json.dumps(report,indent=2))
print('Removed %.2f GiB total; free space now %.2f GiB'%(report['deleted_total_bytes']/2**30,report['free_after_bytes']/2**30))
