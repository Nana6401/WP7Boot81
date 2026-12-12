import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-disk-probe.json').read_text());print('stop',p['stop_reason']);print('last',p['requests'][-1]);print('faults',p['faults']);print('images',p['mapped_pe_images']);print('console',p['console_output'][-2000:]);print('rng',[r for r in p['requests'] if r['service'].startswith('RNG.')]);print('tail',p['requests'][-8:])

