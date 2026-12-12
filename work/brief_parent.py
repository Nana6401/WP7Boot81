import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-parent-disk-probe.json').read_text());print(p['stop_reason']);print(p['faults']);print(p['requests'][-1]);print('parent reads',sum(r['service']=='BlockIO.ReadBlocks' and r['args'][0]=='0x3008a00' for r in p['requests']))
