import json
from pathlib import Path
f=Path('outputs/bootloader/analysis/efi-kernel-handoff-probe.json')
if f.exists():
 p=json.loads(f.read_text());print('stop',p['stop_reason'],'chunks',p['completed_instruction_chunks']);print('kernel',p['kernel_entry']);print('last',p['requests'][-1]);print('faults',p['faults']);print('exit',[r for r in p['requests'] if r['service']=='BootServices.ExitBootServices'])
else:print(Path('work/kernel-handoff-probe.log').read_text()[-4000:])
