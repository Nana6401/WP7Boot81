"""Read-only audit of the retained donor GCC aperture and host RAM backing."""
import json,hashlib
from pathlib import Path
PLAN=Path(__file__).resolve().parent/'live-gcc-alias-plan.json'
def apply_plan(g):
 if not PLAN.exists():return
 p=json.loads(PLAN.read_text())
 if g['kernel_instruction_estimate']!=p['expected_estimate']:raise ValueError('GCC audit checkpoint mismatch')
 u=g['u'];start=0x900000;end=start+0x4000
 regions=[dict(start=hex(a),end_inclusive=hex(b),permissions=c) for a,b,c in u.mem_regions() if a<end and start<=b]
 allocations=[dict(start=hex(a),pages=n) for a,n in g['page_allocations'].items() if a<end and start<a+n*4096]
 pages=[]
 for address in range(start,end,4096):
  try:
   data=bytes(u.mem_read(address,4096));pages.append(dict(address=hex(address),sha256=hashlib.sha256(data).hexdigest(),nonzero_bytes=sum(bool(b) for b in data),demand_backed=address in g['demand_ram'].pages))
  except Exception as e:pages.append(dict(address=hex(address),error=str(e)))
 offsets=[0x3620,0x3624,0x363c,0x3628,0x362c,0x3630,0x3634,0x3638,0x3664,0x3668,0x366c,0x3670,0x3674]
 registers={hex(o):hex(int.from_bytes(u.mem_read(start+o,4),'little')) for o in offsets}
 g['out']['gcc_alias_audit']=dict(regions=regions,firmware_page_allocations=allocations,pages=pages,registers=registers,scope='Read-only physical backing audit; no unmap, RAM write, guest change or sensor result')
 PLAN.rename(PLAN.with_name('live-gcc-alias-plan.applied.json'))
