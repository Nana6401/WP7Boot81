"""Native T16 literal loads fault on the next page, repaired only by guest code."""
import sys,runpy,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import UC_HOOK_INTR
from unicorn.arm_const import *
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import decode_access
old=sys.argv;sys.argv=[old[0]]
try:fixture=runpy.run_path('work/test_cross_page_neon_store.py')
finally:sys.argv=old
cases=[]
for level in (1,2):
 for thumb in (False,True):
  for offset,encoding,immediate,register,rt in [(off,code,imm,reg,index) for off in (0xff0,0xff2) for code,imm,reg,index in (('4b4c',0x4b*4,UC_ARM_REG_R4,4),('dff8b482',0x2b4,UC_ARM_REG_R8,8))]:
   u,first,boundary,repair,value=fixture['cpu'](level,offset,thumb)
   pc=first+offset;address=((pc+4)&~3)+immediate
   u.mem_write(pc,bytes.fromhex(encoding+'7047'));u.mem_write(0xa00000+address-boundary,bytes.fromhex('78563412'))
   u.reg_write(UC_ARM_REG_PC,pc|1);access=decode_access(u)
   assert access['address']==hex(address) and access['data_register']==rt and access['literal']
   events=[]
   def intr(uc,n,data):
    before=bytes(uc.mem_read(repair,4));e=enter_translation_abort(uc,n)
    assert e and e['fault_address']==hex(address) and e['status']==(5 if level==1 else 7)
    assert before==bytes(uc.mem_read(repair,4));events.append(e)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(pc|1,0x10800,count=100)
   assert len(events)==1 and u.reg_read(register)==0x12345678 and u.reg_read(UC_ARM_REG_PC)==0x10800
   cases.append(dict(level=level,thumb_vector=thumb,pc=hex(pc),literal=hex(address),encoding=encoding,native_retry=True))
for offset in (0x3b0,0x3b2):
 u,first,*_=fixture['cpu'](2,offset);pc=first+offset;address=((pc+4)&~3)-0x2b4
 u.mem_write(pc,bytes.fromhex('5ff8b4827047'));u.mem_write(address,bytes.fromhex('efcdab89'));u.reg_write(UC_ARM_REG_PC,pc|1)
 assert decode_access(u)['address']==hex(address)
 u.emu_start(pc|1,0x10800,count=4);assert u.reg_read(UC_ARM_REG_R8)==0x89abcdef
 cases.append(dict(encoding='5ff8b482',pc=hex(pc),literal=hex(address),negative_offset_native_execution=True))
Path('outputs/verification/literal-load-abort-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS:16 native T16/T32 literal-load retries and2 negative-offset executions; PC alignment and loaded values verified')
