import json,collections
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-mmu-probe.json').read_text())
print('setup',p['firmware_mmu']);print('counts',collections.Counter(r['service'] for r in p['requests']))
for r in p['requests']:
 if r['service']!='RuntimeServices.GetTime': print(r)
