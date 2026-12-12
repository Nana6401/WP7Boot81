"""Native A32 fetch faults enter guest abort handlers, with no host PTE repair."""
import sys,struct,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
cases=[]
for level in (1,2):
 for thumb_vector in (False,True):
  for mode in (0x110,0x113):
   u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,bytes.fromhex('4f70a0e300f020e3'))
   tables,_=build_identity([(0x10000,0x50000)]+([(0x801000,4096)] if level==2 else []),0x40000);u.mem_write(0x40000,tables)
   with open('work/prefetch_vector_'+('thumb' if thumb_vector else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
   u.mem_write(0x20000,vector);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb_vector)<<30))
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,mode);u.reg_write(UC_ARM_REG_SP,0x50000);events=[]
   def intr(u,n,d):
    assert n==3;before=bytes(u.mem_read(0x40000,0x4000));e=enter_translation_abort(u,n);assert e and e['access']['size']==4 and e['saved_cpsr']==hex(mode)
    assert before==bytes(u.mem_read(0x40000,0x4000));assert u.reg_read(UC_ARM_REG_LR)==0x800004;assert u.reg_read(UC_ARM_REG_SPSR)==mode;events.append(e)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x800000,0x800004,count=100)
   assert len(events)==1 and u.reg_read(UC_ARM_REG_R7)==79 and u.reg_read(UC_ARM_REG_CPSR)==mode,(level,thumb_vector,mode,len(events),u.reg_read(UC_ARM_REG_R7),hex(u.reg_read(UC_ARM_REG_CPSR)),hex(u.reg_read(UC_ARM_REG_PC)))
   assert u.cpr_read(15,0,5,0,1,0,False)==(5 if level==1 else 7) and u.cpr_read(15,0,6,0,2,0,False)==0x800000
   assert u.cpr_read(15,0,5,0,0,0,False)==0 and u.cpr_read(15,0,6,0,0,0,False)==0
   u.reg_write(UC_ARM_REG_PC,0x800000);assert enter_translation_abort(u,3) is None
   u.reg_write(UC_ARM_REG_PC,0);assert enter_translation_abort(u,4) is None
   u.mem_write(0x40000,bytes(4)) # Unmapped null section for the separate entry-only check.
   e=enter_translation_abort(u,3);assert e and e['status']==5 and e['fault_address']=='0x0' and u.reg_read(UC_ARM_REG_LR)==4
   assert enter_translation_abort(u,3) is None # Recursive ABT context rejected.
   cases.append(dict(level=level,thumb_vector=thumb_vector,user=mode&31==0x10,native_guest_repair=True,null_fetch_delivered=True))
Path('outputs/verification/a32-prefetch-5000m-tests.json').write_text(json.dumps(dict(passed=True,cases=cases,valid_mappings_not_faulted=True,a32_data_abort_still_rejected=True,recursive_abort_rejected=True,no_host_pte_repair=True),indent=2))
print('PASS: 8 native A32 prefetch cases; ARM/Thumb handlers, user/SVC, correct IFAR/IFSR/LR/SPSR, null fetch and negative controls')
