"""Extend the existing native two-page fixture to unaligned scalar transfers."""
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
for thumb in (False,True):
 for level in (1,2):
  for write,code in ((False,'0868'),(True,'0a60')):
   for offset in (0xffd,0xffe,0xfff):
    u,first,boundary,repair,value=fixture['cpu'](level,offset,thumb)
    u.mem_write(0x10000,bytes.fromhex(code+'7047'));u.reg_write(UC_ARM_REG_R1,first+offset);u.reg_write(UC_ARM_REG_R2,0x44332211)
    u.cpr_write(15,0,1,0,0,0,False,u.cpr_read(15,0,1,0,0,0,False)&~2)
    events=[]
    def intr(uc,n,data):
     before=bytes(uc.mem_read(repair,4));e=enter_translation_abort(uc,n)
     assert e and e['cross_page_access'] and e['fault_address']==hex(boundary)
     assert before==bytes(uc.mem_read(repair,4));events.append(e)
    u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
    assert len(events)==1 and u.reg_read(UC_ARM_REG_R1)==first+offset
    expected=bytes.fromhex('11223344') if write else b'\xcc'*(4096-offset)+b'\xdd'*(4-(4096-offset))
    if write:assert debug_read(u,first+offset,4)==expected
    else:assert u.reg_read(UC_ARM_REG_R0)==int.from_bytes(expected,'little')
    cases.append(dict(level=level,thumb_vector=thumb,write=write,offset=offset,native_retry=True))
guards=[]
for kind in ('no_ram_declaration','outside_ram','alignment_enabled','second_page_valid'):
 u,first,boundary,repair,value=fixture['cpu'](2,0xffe)
 u.mem_write(0x10000,bytes.fromhex('0868'));u.reg_write(UC_ARM_REG_R1,first+0xffe);u.reg_write(UC_ARM_REG_PC,0x10001)
 if kind=='no_ram_declaration':del u._native_restartable_ram_ranges
 elif kind=='outside_ram':u._native_restartable_ram_ranges=((0x10000,0x60000),)
 elif kind=='alignment_enabled':u.cpr_write(15,0,1,0,0,0,False,u.cpr_read(15,0,1,0,0,0,False)|2)
 elif kind=='second_page_valid':u.mem_write(repair,value.to_bytes(4,'little'))
 before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(repair,4)))
 assert enter_translation_abort(u,4) is None
 assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR),bytes(u.mem_read(repair,4)))
 guards.append(kind)
Path('outputs/verification/cross-page-scalar-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases,guards=guards),indent=2))
print('PASS:24 native unaligned cross-page scalar load/store retries with guest-only PTE repair')
