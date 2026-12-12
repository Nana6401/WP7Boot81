import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from elftools.elf.elffile import ELFFile
from arm_yield_hint import consume_yield
with open('work/yield_condition_fixture.o','rb') as f:code=ELFFile(f).get_section_by_name('.text').data()
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,code);u.reg_write(UC_ARM_REG_R0,2);u.reg_write(UC_ARM_REG_LR,0x10801);events=[]
def hint(uc,address,size,data):
 before=uc.reg_read(UC_ARM_REG_CPSR);assert consume_yield(uc,address,size,lambda u,a,n:bytes(u.mem_read(a,n)));assert uc.reg_read(UC_ARM_REG_CPSR)==before;events.append(dict(cpsr=hex(before),zero=bool(before&(1<<30))))
u.hook_add(UC_HOOK_CODE,hint,begin=0x10002,end=0x10002);u.emu_start(0x10001,0x10800,count=30)
assert len(events)==2 and not events[0]['zero'] and events[1]['zero'] and u.reg_read(UC_ARM_REG_R0)==0 and u.reg_read(UC_ARM_REG_R1)==0x33
assert u.reg_read(UC_ARM_REG_PC)==0x10800
u.reg_write(UC_ARM_REG_CPSR,0x873);assert not consume_yield(u,0x10002,2,lambda u,a,n:bytes(u.mem_read(a,n)))
u.reg_write(UC_ARM_REG_CPSR,0x73);assert not consume_yield(u,0x10000,2,lambda u,a,n:bytes(u.mem_read(a,n)))
Path('outputs/verification/kernel-yield-condition-tests.json').write_text(json.dumps(dict(passed=True,native_conditional_branch_took_both_paths=True,cpsr_preserved=True,predicated_and_non_hint_rejected=True,events=events),indent=2));print('YIELD hint preserves flags; native branch loops then exits without bypass')
