import json,collections,sys
from pathlib import Path
p=json.loads(Path('outputs/bootloader/analysis/efi-parent-disk-v2-probe.json').read_text());print('pc',p['pc'],'images',p['mapped_pe_images'],'requests',len(p['requests']),'console',p['console_output'][-1000:]);print(collections.Counter(r['service'] for r in p['requests']));print('last reads',[r for r in p['requests'] if r['service']=='BlockIO.ReadBlocks'][-3:])
