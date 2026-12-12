from pathlib import Path
import re,json
results=[]
for name in ['DALConfig.dll','DAL0DRIVER.dll','DALSYSDRIVERS.dll','DALBUSES.dll','DALSys.dll']:
 path=Path('outputs/extracted/lumia800-xip/fs/Windows')/name
 if not path.exists():continue
 data=path.read_bytes();strings=[(m.start(),m.group().decode('ascii')) for m in re.finditer(rb'[ -~]{5,}',data)]
 found=[dict(offset=hex(a),text=s) for a,s in strings if any(w in s.lower() for w in ['uart','phys','gpio','interrupt'])]
 print(name,found[:35]);results.append(dict(file=str(path),strings=found))
Path('outputs/driver-port/uart/dal-resource-strings.json').write_text(json.dumps(results,indent=2))
