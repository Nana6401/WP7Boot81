"""Execute real faulting NEON loads and guest page repair in a fresh A8 CPU."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu,NORMAL_WBWA
from arm_data_abort import enter_translation_abort
cases=[]
for size,code in ((8,'21f90d07'),(16,'21f90d0a'),(32,'21f90d02')):
 for thumb in (False,True):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
  u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);payload=bytes(range(32));u.mem_write(0x800000,payload)
  tables,_=build_identity([(0x10000,0x50000),(0x800000,4096)],0x40000);u.mem_write(0x40000,tables)
  coarse=int.from_bytes(u.mem_read(0x40020,4),'little')&~1023;repair=coarse;writable=0x800000|NORMAL_WBWA
  u.mem_write(repair,b'\0'*4);install_cpu(u,0x40000)
  with open('work/cross_page_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
  u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl&~((1<<30)|(1<<13)))|(int(thumb)<<30))
  u.cpr_write(15,0,1,1,2,0,False,u.cpr_read(15,0,1,1,2,0,False)|0xc00);u.cpr_write(15,0,1,0,2,0,False,0xf00000);u.reg_write(UC_ARM_REG_FPEXC,0x40000000)
  u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000)
  u.reg_write(UC_ARM_REG_R1,0x800000);u.reg_write(UC_ARM_REG_R4,repair);u.reg_write(UC_ARM_REG_R5,writable)
  for r in (UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3):u.reg_write(r,0xffffffffffffffff)
  u.mem_write(0x10000,bytes.fromhex(code+'00bf'));events=[]
  def intr(uc,n,data):
   before=bytes(uc.mem_read(repair,4));e=enter_translation_abort(uc,n)
   assert e and e['status']==7 and bytes(uc.mem_read(repair,4))==before;events.append(e)
  u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10006,count=100)
  assert len(events)==1 and events[0]['vector_load_observation']['registers_match_memory']
  assert u.reg_read(UC_ARM_REG_R1)==0x800000+size and bytes(u.mem_read(0x800000,32))==payload
  if size==8:assert u.reg_read(UC_ARM_REG_D1)==0xffffffffffffffff
  cases.append(dict(size=size,thumb_vector=thumb,native_retry=True))
Path('outputs/verification/neon-load-retry-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS:6 native NEON load retries; exact bytes/registers/writeback and guest-only page repair')
