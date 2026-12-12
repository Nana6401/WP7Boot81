import json
from pathlib import Path
b=json.loads(Path('outputs/bootloader/analysis/donor-bcd.json').read_text())
for obj in b:
 if obj['id']=='{7619dcc9-fafe-11d9-b411-000476eba25f}':print(json.dumps(obj,indent=2))
