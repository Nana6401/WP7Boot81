import sys,json
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from arm_data_abort import enter_translation_abort
from elftools.elf.elffile import ELFFile
results=[]
for operation in ['read','word_write','half_write','multiple_write','multiple_write_offset4']:
 write=operation!='read';half=operation=='half_write';multiple=operation.startswith('multiple');wide_write=write and not half
 offset=4 if operation.endswith('offset4') else 0
 for level in [1,2]:
  for thumb in [False,True]:
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_map(0x800000,0x1000);u.mem_write(0x800000,b'\x5a')
   tables,_=build_identity([(0x10000,0x50000)]+([(0x801000,0x1000)] if level==2 else []),0x40000);u.mem_write(0x40000,tables);u.mem_write(0x10000,bytes.fromhex('137800bf'))
   with open('work/abort_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
   u.mem_write(0x20000,vector);install_cpu(u,0x40000);u.cpr_write(15,0,12,0,0,0,False,0x20000)
   s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
   u.reg_write(UC_ARM_REG_CPSR,0x17);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_CPSR,0x73);u.reg_write(UC_ARM_REG_SP,0x50000);u.reg_write(UC_ARM_REG_R2,0x800000)
   # Unsupported exception numbers, instruction forms, IT blocks and abort-mode
   # recursion are rejected without touching architectural state.
   for cpsr,ins,number in [(0x73,'1378',2),(0x73,'00bf',4),(0x873,'1378',4),(0x77,'1378',4)]:
    u.reg_write(UC_ARM_REG_CPSR,cpsr);u.reg_write(UC_ARM_REG_PC,0x10001);u.mem_write(0x10000,bytes.fromhex(ins));u.ctl_flush_tb()
    before=(u.reg_read(UC_ARM_REG_CPSR),u.reg_read(UC_ARM_REG_PC),u.cpr_read(15,0,6,0,0,0,False))
    assert enter_translation_abort(u,number) is None
    assert before==(u.reg_read(UC_ARM_REG_CPSR),u.reg_read(UC_ARM_REG_PC),u.cpr_read(15,0,6,0,0,0,False))
   u.reg_write(UC_ARM_REG_CPSR,0x73)
   u.reg_write(UC_ARM_REG_R6,0x800000);u.reg_write(UC_ARM_REG_R8,0x1234abcd)
   u.reg_write(UC_ARM_REG_R0,0x800000);u.reg_write(UC_ARM_REG_R3,0x1234abcd)
   if multiple:
    u.reg_write(UC_ARM_REG_R3,0x800000+offset);u.reg_write(UC_ARM_REG_R1,0x11223344);u.reg_write(UC_ARM_REG_R12,0x55667788)
   code='a3e8021000bf' if multiple else ('438000bf' if half else ('c6f8008000bf' if write else '137800bf'))
   u.mem_write(0x10000,bytes.fromhex(code));u.ctl_flush_tb()
   events=[]
   def intr(uc,n,data):
    if multiple:assert uc.reg_read(UC_ARM_REG_R3)==0x800000+offset,'STM wrote back before fault handling'
    native=dict(dfsr=uc.cpr_read(15,0,5,0,0,0,False),dfar=uc.cpr_read(15,0,6,0,0,0,False));event=enter_translation_abort(uc,n);assert event is not None;event['native_fault_registers']=native;events.append(event)
   u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10001,0x10006 if wide_write else 0x10004,count=100)
   assert len(events)==1
   if multiple:
    assert bytes(u.mem_read(0x800000+offset,8))==bytes.fromhex('4433221188776655')
    assert u.reg_read(UC_ARM_REG_R3)==0x800008+offset
   elif half:assert bytes(u.mem_read(0x800000,4))==bytes.fromhex('5a00cdab')
   elif write:assert bytes(u.mem_read(0x800000,4))==bytes.fromhex('cdab3412')
   else:assert u.reg_read(UC_ARM_REG_R3)==0x5a
   assert u.reg_read(UC_ARM_REG_PC)==(0x10006 if wide_write else 0x10004) and u.reg_read(UC_ARM_REG_CPSR)&255==0x73 and u.reg_read(UC_ARM_REG_SP)==0x50000
   assert u.cpr_read(15,0,5,0,0,0,False)==((5 if level==1 else 7)|(0x800 if write else 0)) and u.cpr_read(15,0,6,0,0,0,False)==(0x800002 if half else 0x800000+offset)
   assert enter_translation_abort(u,4) is None
   results.append(dict(operation=operation,write=write,level=level,thumb_vector=thumb,handler_repaired_pte=True,native_faulting_instruction_retried=True,event=events[0]))
Path('outputs/verification/data-abort-entry-tests.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('Native ARM/Thumb guest page-fault repair and retry passed')
