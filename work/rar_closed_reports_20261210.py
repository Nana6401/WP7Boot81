"""RAR closed report files; verify CRC and every extracted SHA before cleanup."""
import json,subprocess,hashlib,time
from pathlib import Path
root=Path.cwd();folder=root/'outputs/bootloader/analysis';stamp=str(time.time_ns());archive=root/'outputs/archives'/('closed-boot-reports-20261210-'+stamp+'.rar');verification=root/'work'/('rar-verify-20261210-'+stamp);verification.mkdir()
keep={'efi-ijpeg-power-3750m-20261208.json','efi-slimbus-disabled-status-3750m-20261208.json','efi-slimbus-four-ee-replay-3750m-20261208.json'}
files=sorted(p for p in folder.glob('efi-*.json') if (p.name.startswith('efi-durable-continuation-') or '3750m-20261208' in p.name) and p.name not in keep)
assert files and len({p.name for p in files})==len(files)
rows=[dict(path=str(p.resolve()),name=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files]
listing=root/'work'/('rar-input-20261210-'+stamp+'.txt');listing.write_text('\n'.join(str(p.relative_to(root)) for p in files)+'\n',encoding='utf-8')
rar=r'C:\Program Files\WinRAR\Rar.exe';print('RAR_CREATE '+str(len(files))+' files '+str(sum(r['bytes'] for r in rows))+' bytes',flush=True)
subprocess.run([rar,'a','-ma5','-m3','-ep1','-idq','-y',str(archive),'@'+str(listing)],cwd=root,check=True)
subprocess.run([rar,'t','-idq',str(archive)],cwd=root,check=True)
subprocess.run([rar,'x','-idq','-o-','-y',str(archive),str(verification)+'\\'],cwd=root,check=True)
for r in rows:
 p=verification/r['name'];assert p.is_file() and p.stat().st_size==r['bytes'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];assert hashlib.sha256(Path(r['path']).read_bytes()).hexdigest()==r['sha256'];r['extracted_path']=str(p.resolve())
manifest=dict(archive=str(archive),archive_bytes=archive.stat().st_size,source_bytes=sum(r['bytes'] for r in rows),verified=True,files=rows,verification_directory=str(verification),input_list=str(listing),cleanup_completed=False)
path=root/'outputs/verification/rar-report-archive-20261210.json';path.write_text(json.dumps(manifest,indent=2));print(json.dumps({k:v for k,v in manifest.items() if k!='files'}),flush=True)
