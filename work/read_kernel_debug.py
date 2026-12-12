import json
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-kernel-debug-probe.json').read_text());print(p['stop_reason']);print(json.dumps(p['kernel_debug_events'],indent=2))
