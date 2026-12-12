import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-parent-disk-extended-probe.json').read_text());print('stop',p['stop_reason'],'chunks',p['completed_instruction_chunks']);print('last',p['requests'][-1]);print('faults',p['faults']);print('images',p['mapped_pe_images']);print('main tail',[(c['rva'],c['r0']) for c in p['device_checkpoints'] if 0x29e8<=int(c['rva'],16)<0x33e8][-18:])
