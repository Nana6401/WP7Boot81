import sys,json,subprocess,time
from pathlib import Path
ROOT=Path.cwd();py=sys.executable
report='efi-replay-iommu-20261208.json'
for n in range(64):
 p=json.loads((ROOT/'outputs/bootloader/analysis'/report).read_text());count=p['kernel_instruction_estimate'] if 'kernel_instruction_estimate' in p else None
 state=json.loads(subprocess.check_output([py,'work/live_probe_command.py','status'],text=True));count=state['estimated_kernel_instructions'];pc=int(state['pc'],16)
 if pc not in (0x8a228436,0x8a2284f8) or 'UNMAPPED' not in state['last_stop']:print('STOP',state,flush=True);break
 f=p['faults'][-1];address=int(f['address'],16);base=address-(0x800 if pc==0x8a228436 else 0)
 if not (0x07200000<=base<0x07f00000 and (base&0xfffff)<0x10000) or base&4095:raise ValueError(f)
 Path('work/live-iommu-bank.json').write_text(json.dumps(dict(count=count,base=base)))
 r=json.loads(subprocess.check_output([py,'work/live_probe_command.py','reload_adapters','--wait','30'],text=True));assert r['ok'],r
 report='efi-iommu-context-'+str(time.time_ns())+'.json'
 r=subprocess.check_output([py,'work/live_probe_command.py','resume','--chunks','32','--report-name',report,'--wait','30'],text=True);print(hex(base),r,flush=True)
 if 'queued' in r:break
