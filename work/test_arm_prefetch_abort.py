import sys,json,struct
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import diagnose_access
cases=[]
for level,domain in [(1,0),(2,0),(2,1)]:
 for thumb in [False,True]:
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,bytes.fromhex('4f2700bf'))
  tables,_=build_identity([(0x10000,0x50000)]+([(0x801000,4096)] if level==2 else []),0x40000);u.mem_write(0x40000,tables)
  with open('work/prefetch_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
  u.mem_write(0x20000,vector);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
  if domain:
   first=struct.unpack('<I',u.mem_read(0x40020,4))[0];u.mem_write(0x40020,struct.pack('<I',first|(domain<<5)));u.cpr_write(15,0,3,0,0,0,False,5)
  u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000);events=[]
  def intr(uc,n,data):
   diagnostic=diagnose_access(uc,n);assert n==3 and diagnostic['mapping']['kind']=='translation';event=enter_translation_abort(uc,n);assert event and event['vector']=='0x2000c';events.append(event)
  u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x800001,0x800004,count=100)
  assert len(events)==1 and u.reg_read(UC_ARM_REG_R7)==79 and u.reg_read(UC_ARM_REG_PC)==0x800004
  assert u.reg_read(UC_ARM_REG_CPSR)&255==0x73 and u.reg_read(UC_ARM_REG_SP)==0x50000
  assert u.cpr_read(15,0,5,0,1,0,False)==(5 if level==1 else 7) and u.cpr_read(15,0,6,0,2,0,False)==0x800000
  assert u.cpr_read(15,0,5,0,0,0,False)==0 and u.cpr_read(15,0,6,0,0,0,False)==0
  # A valid translation must never be converted into a fabricated prefetch fault.
  u.reg_write(UC_ARM_REG_PC,0x800001);assert enter_translation_abort(u,3) is None
  cases.append(dict(level=level,domain=domain,thumb_vector=thumb,native_guest_repaired_mapping=True,faulting_code_executed=True,instruction_fault_registers_correct=True,data_fault_registers_preserved=True,event=events[0]))
Path('outputs/verification/prefetch-abort-entry-tests.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2));print('Native prefetch faults repaired and code resumed through ARM/Thumb guest handlers')
