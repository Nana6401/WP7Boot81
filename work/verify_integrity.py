from pathlib import Path
import json,hashlib,time
root=Path(__file__).resolve().parents[1]
out=root/'outputs/verification';out.mkdir(exist_ok=True)
def digest(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest().upper()
checks=[]
manifest=json.loads((root/'outputs/firmware-backups/manifest.json').read_text())
for record in manifest:
    for kind,key in [('original','Source'),('backup','Backup')]:
        path=Path(record[key]);actual=digest(path)
        checks.append(dict(kind=kind,path=str(path),bytes=path.stat().st_size,sha256=actual,
                           passed=actual==record['SHA256'] and path.stat().st_size==record['Bytes']))
device=json.loads((root/'outputs/device-backup/full-disk-manifest.json').read_text())
path=Path(device['Image']);actual=digest(path)
checks.append(dict(kind='full_device_image',path=str(path),bytes=path.stat().st_size,sha256=actual,
                   passed=actual==device['SHA256']==device['ReadStreamSHA256'] and path.stat().st_size==device['Bytes']))
files=json.loads((root/'outputs/device-backup/image3-manifest.json').read_text())
for record in files:
    path=root/'outputs/device-backup/image3'/record['File'];actual=digest(path)
    checks.append(dict(kind='device_boot_file',path=str(path),bytes=path.stat().st_size,sha256=actual,
                       passed=actual==record['SHA256'] and path.stat().st_size==record['Bytes']))
report=dict(utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),passed=all(c['passed'] for c in checks),checks=checks)
(out/'integrity.json').write_text(json.dumps(report,indent=2))
print(f'Integrity: {sum(c["passed"] for c in checks)}/{len(checks)} checks passed',flush=True)
if not report['passed']:raise SystemExit(1)
