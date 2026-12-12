import json,sys,uuid
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
import pefile
p=json.loads(Path('outputs/bootloader/analysis/efi-donor-storage-probe.json').read_text())
print('last',p['requests'][-1]);print('console',p['console_output'][-2000:]);print('allocations',[x.get('allocated_address') for x in p['requests'] if 'allocated_address' in x]);print('writes',sum(x['service']=='BlockIO.WriteBlocks' for x in p['requests']))
