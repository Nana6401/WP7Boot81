"""Native T16 SP-relative accesses across user/SVC and ARM/Thumb abort vectors."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import decode_access,REGS
cases=[]
for write in (False,True):
 for mode in (0x70,0x73):
  for thumb in (False,True):
   for rt in (2,7):
    for offset in (0x68,0x3fc):
     u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000+offset,struct.pack('<I',0x12345678))
     tables,_=build_identity([(0x10000,0x50000)],0x40000);u.mem_write(0x40000,tables);install_cpu(u,0x40000)
     with open('work/abort_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:u.mem_write(0x20000,ELFFile(f).get_section_by_name('.text').data())
     u.cpr_write(15,0,12,0,0,0,False,0x20000);ctl=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(ctl&~((1<<30)|(1<<13)))|(int(thumb)<<30))
     u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,mode);u.reg_write(UC_ARM_REG_SP,0x800000);u.reg_write(REGS[rt],0xaabbccdd)
     code=0x9000|(0 if write else 0x800)|(rt<<8)|(offset//4);u.mem_write(0x10000,struct.pack('<H',code));u.reg_write(UC_ARM_REG_PC,0x10001);d=decode_access(u);assert d['address']==hex(0x800000+offset) and d['base_register']==13 and d['write']==write
     events=[]
     def intr(uc,n,data):
      before=bytes(uc.mem_read(0x40020,4));e=enter_translation_abort(uc,n);assert e and bytes(uc.mem_read(0x40020,4))==before;events.append(e)
     u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10002,count=100)
     assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10002 and u.reg_read(UC_ARM_REG_SP)==0x800000 and u.reg_read(UC_ARM_REG_CPSR)&255==mode
     if write:assert bytes(u.mem_read(0x800000+offset,4))==bytes.fromhex('ddccbbaa')
     else:assert u.reg_read(REGS[rt])==0x12345678
     cases.append(dict(write=write,mode=mode,thumb_vector=thumb,rt=rt,offset=offset))
Path('outputs/verification/t16-stack-relative-20261208.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2));print('PASS:',len(cases),'native stack-relative load/store retries, user/SVC, ARM/Thumb vectors, exact register bytes and unchanged SP')
