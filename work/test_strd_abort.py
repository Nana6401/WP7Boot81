"""Observed STRD preserves register order/base across native guest abort repair."""
import sys,runpy,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import UC_HOOK_INTR
from unicorn.arm_const import *
from arm_data_abort import enter_translation_abort
from armv7_mmu import debug_read
old=sys.argv;sys.argv=[old[0]]
try:fixture=runpy.run_path('work/test_cross_page_neon_store.py')
finally:sys.argv=old
cases=[]
for level in (1,2):
 for thumb in (False,True):
  for offset in (0xffc,0x1004):
   u,first,boundary,repair,value=fixture['cpu'](level,offset,thumb)
   address=first+offset;u.mem_write(0x10000,bytes.fromhex('c8e902327047'))
   u.reg_write(UC_ARM_REG_R8,address-8);u.reg_write(UC_ARM_REG_R3,0x44332211);u.reg_write(UC_ARM_REG_R2,0xddccbbaa);events=[]
   def intr(uc,n,data):
    before=(bytes(uc.mem_read(repair,4)),bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)))
    e=enter_translation_abort(uc,n);assert e and e['fault_address']==hex(boundary if offset<4096 else address)
    assert before==(bytes(uc.mem_read(repair,4)),bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)));events.append(e)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
   assert len(events)==1 and debug_read(u,address,8)==bytes.fromhex('11223344aabbccdd')
   assert u.reg_read(UC_ARM_REG_R8)==address-8 and u.reg_read(UC_ARM_REG_R3)==0x44332211 and u.reg_read(UC_ARM_REG_R2)==0xddccbbaa
   cases.append(dict(level=level,thumb_vector=thumb,offset=offset,native_retry=True))
Path('outputs/verification/strd-abort-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS:8 native STRD abort retries, noncontiguous pages, exact register order, unchanged base and guest-only page repair')
