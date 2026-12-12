from pathlib import Path
import json
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-a15-control.json').read_text());print(p['stop_reason']);print(p['faults']);print('kernel',p['kernel_entry']);print('last',p['requests'][-1] if p['requests'] else None);print('debug',p['kernel_debug_events'])
