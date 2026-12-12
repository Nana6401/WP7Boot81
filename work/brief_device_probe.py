import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-device-probe.json').read_text());print(p['stop_reason']);print(json.dumps(p['device_checkpoints'],indent=2))
