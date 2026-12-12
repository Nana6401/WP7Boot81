import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-storage-probe.json').read_text())
print(p['stop_reason']);print(p['requests'][-1]);print('requests',len(p['requests']),'faults',p['faults'])
print([x for x in p['requests'] if x['service'].startswith('BlockIO')])
