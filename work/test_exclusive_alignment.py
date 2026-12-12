from pathlib import Path
import sys,struct,json
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from arm_fault_diagnostics import diagnose_access
cases=[]
for thumb in [False,True]:
 for alignment_enabled in [False,True]:
  for mapped in [False,True]:
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,4096);u.mem_write(0x800000,b'KEEP')
   ranges=[(0x10000,0x50000)]+([(0x800000,4096)] if mapped else []);tables,_=build_identity(ranges,0x40000);u.mem_write(0x40000,tables);u.mem_write(0x10000,bytes.fromhex('52e8001f66277047'))
   with open('work/alignment_dispatch_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
   u.mem_write(0x20000,vector);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)|2))|(int(thumb)<<30)|(int(alignment_enabled)<<1))
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000);u.reg_write(UC_ARM_REG_LR,0x10801);u.reg_write(UC_ARM_REG_R2,0x800001);u.reg_write(UC_ARM_REG_R1,0xdeadbeef);events=[]
   def intr(uc,n,data):
    diagnostic=diagnose_access(uc,n);assert n==4 and diagnostic['architectural_fault_kind']=='alignment';event=enter_translation_abort(uc,n);assert event and event['status']==1 and event['fault_kind']=='alignment';events.append(event)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10800,count=100)
   assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R7)==0x66 and u.reg_read(UC_ARM_REG_R1)==0xdeadbeef
   assert struct.unpack('<III',u.mem_read(0x30000,12))==(1,0x800001,1) and bytes(u.mem_read(0x800000,4))==b'KEEP'
   assert u.reg_read(UC_ARM_REG_SP)==0x50000 and u.reg_read(UC_ARM_REG_CPSR)&255==0x73
   cases.append(dict(thumb_vector=thumb,sctlr_alignment_check=alignment_enabled,page_mapped=mapped,alignment_fault_before_translation=True,native_handler_dispatched_without_retry=True,destination_and_memory_unchanged=True))
Path('outputs/verification/exclusive-alignment-controls.json').write_text(json.dumps(dict(passed=True,cases=cases,scope='Mandatory LDREX word alignment; native guest handler chooses recovery, no kernel self-test bypass'),indent=2));print('Eight native LDREX alignment/dispatch controls passed, independent of SCTLR.A and translation')
