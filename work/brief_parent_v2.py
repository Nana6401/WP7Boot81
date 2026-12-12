import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-parent-disk-v2-probe.json').read_text());print(p['stop_reason']);print('faults',p['faults']);print('last',p['requests'][-1]);print('main',[(c['rva'],c['r0']) for c in p['device_checkpoints'] if 0x29e8<=int(c['rva'],16)<0x33e8]);print('parent reads',sum(r['service']=='BlockIO.ReadBlocks' and r['args'][0]=='0x3008a00' for r in p['requests']))
