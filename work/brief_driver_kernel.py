from pathlib import Path
import json
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-driver-probe.json').read_text());print('stop',p['stop_reason']);print('faults',p['faults']);print('PC',p['pc']);print('blocks',p['kernel_blocks'][-12:]);print('lastservice',p['requests'][-1])
