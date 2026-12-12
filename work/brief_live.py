import json
from pathlib import Path
p=json.loads(Path('work/winload-live-checkpoint.json').read_text());print({k:v for k,v in p.items() if k!='recent_blocks'});print('tail',p['recent_blocks'][-3:])
