from pathlib import Path
import json
f=Path('outputs/bootloader/analysis/efi-device-main-probe.json')
if f.exists():
 p=json.loads(f.read_text());print(p['stop_reason']);print('last',p['requests'][-1]);print('main',[(c['rva'],c['r0']) for c in p['device_checkpoints'] if 0x29e8<=int(c['rva'],16)<0x33e8])
