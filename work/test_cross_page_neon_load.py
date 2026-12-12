"""Native cross-page VLD1 retries with noncontiguous physical backing."""
import sys,runpy,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import UC_HOOK_INTR
from unicorn.arm_const import *
from arm_data_abort import enter_translation_abort
old=sys.argv;sys.argv=[old[0]]
try:fixture=runpy.run_path('work/test_cross_page_neon_store.py')
finally:sys.argv=old
cases=[]
registers=[UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3]
for size,code in ((8,'21f90d07'),(16,'21f90d0a'),(32,'21f90d02'),(2,'a1f90d01')):
 for level in (1,2):
  for thumb in (False,True):
   for offset in ((0x1004,0xfff) if size==2 else (0xffc,0xfff)):
    u,first,boundary,repair,value=fixture['cpu'](level,offset,thumb)
    u.mem_write(0x10000,bytes.fromhex(code+'7047'));u.reg_write(UC_ARM_REG_R1,first+offset);events=[]
    for reg in registers:u.reg_write(reg,0x1122334455667788)
    def intr(uc,n,data):
     before=(bytes(uc.mem_read(repair,4)),bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)))
     assert uc.reg_read(UC_ARM_REG_R1)==first+offset
     e=enter_translation_abort(uc,n);assert e and not e.get('cross_page_store') and e['fault_address']==hex(boundary if offset<4096 else first+offset)
     assert before==(bytes(uc.mem_read(repair,4)),bytes(uc.mem_read(first,4096)),bytes(uc.mem_read(0xa00000,4096)));events.append(e)
    u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
    prefix=max(0,4096-offset);expected=b'\xcc'*prefix+b'\xdd'*(size-prefix)
    actual=bytes(u.reg_read(reg)&255 for reg in registers[:2]) if size==2 else b''.join(u.reg_read(reg).to_bytes(8,'little') for reg in registers[:size//8])
    assert len(events)==1 and actual==expected and u.reg_read(UC_ARM_REG_R1)==first+offset+size
    assert events[0]['vector_load_observation']['registers_match_memory']
    if size==16:assert all(u.reg_read(reg)==0x1122334455667788 for reg in registers[2:])
    if size==8:assert u.reg_read(UC_ARM_REG_D1)==0x1122334455667788
    if size==2:
     assert all(u.reg_read(reg)&~255==0x1122334455667700 for reg in registers[:2])
     assert events[0]['vector_load_observation']['untouched_lane_bits_preserved']
    cases.append(dict(size=size,level=level,thumb_vector=thumb,offset=offset,native_retry=True))
guards=[]
for kind in ('no_ram_declaration','outside_ram','second_page_valid'):
 u,first,boundary,repair,value=fixture['cpu'](2,0xffc)
 u.mem_write(0x10000,bytes.fromhex('21f90d07'));u.reg_write(UC_ARM_REG_R1,first+0xffc);u.reg_write(UC_ARM_REG_PC,0x10001)
 if kind=='no_ram_declaration':del u._native_restartable_ram_ranges
 elif kind=='outside_ram':u._native_restartable_ram_ranges=((0x10000,0x60000),)
 else:u.mem_write(repair,value.to_bytes(4,'little'))
 assert enter_translation_abort(u,4) is None;guards.append(kind)
Path('outputs/verification/cross-page-neon-load-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases,guards=guards),indent=2))
print('PASS:32 native NEON/lane-load retries; exact bytes/registers/writeback, guest page repair and RAM guards')
