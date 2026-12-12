import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-mmu-probe.json').read_text())
print(p['stop_reason'])
print(p.get('winload_checkpoints'))
