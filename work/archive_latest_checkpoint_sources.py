"""Archive exact source dependencies of the latest checkpoint without execution."""
import json,zipfile,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
saved=json.loads((ROOT/'outputs/checkpoints/latest.json').read_text())
path=Path(saved['path'])
if hashlib.sha256(path.read_bytes()).hexdigest()!=saved['sha256']:raise RuntimeError('Checkpoint hash mismatch')
with zipfile.ZipFile(path) as z:manifest=json.loads(z.read('manifest.json'))
archive=path.with_suffix('.sources.zip');temporary=archive.with_suffix('.partial')
with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for name,digest in manifest['dependencies'].items():
  source=Path(name);data=source.read_bytes()
  if hashlib.sha256(data).hexdigest()!=digest:raise RuntimeError('Source no longer matches checkpoint: '+name)
  z.writestr(source.relative_to(ROOT).as_posix(),data)
 z.writestr('baseline-checkpoint.json',json.dumps(saved,indent=2))
temporary.replace(archive)
print(json.dumps(dict(archive=str(archive),dependencies=len(manifest['dependencies']),bytes=archive.stat().st_size)))
