import json
from pathlib import Path
p=json.loads(Path('outputs/verification/current-storage-guard.json').read_text());print({k:p.get(k) for k in ['stop_reason','probe_stop_reason','elapsed_seconds','free_min_bytes','free_max_bytes','child_pid']})
