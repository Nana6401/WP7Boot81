from pathlib import Path
import json
p=json.loads(Path('outputs/bootloader/analysis/efi-runtime-handoff-probe.json').read_text());print('stop',p['stop_reason']);print('kernel',p['kernel_entry']);print('last',p['requests'][-1]);print('faults',p['faults']);print('map',p['runtime_virtual_map']);print('pc',p['pc'])
