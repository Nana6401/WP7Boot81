import sys,struct,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from arm_irq_entry import enter_irq
from elftools.elf.elffile import ELFFile
from unicorn import *
from unicorn.arm_const import *
results=[]
for thumb in [False,True]:
 with open('work/irq_vector_'+('thumb' if thumb else 'arm')+'.o','rb') as f:vector=ELFFile(f).get_section_by_name('.text').data()
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);u.mem_write(0x10000,bytes.fromhex('07247047'));u.mem_write(0x20000,vector)
 u.cpr_write(15,0,12,0,0,0,False,0x20000);s=u.cpr_read(15,0,1,0,0,0,False);u.cpr_write(15,0,1,0,0,0,False,(s&~((1<<30)|(1<<13)))|(int(thumb)<<30))
 u.reg_write(UC_ARM_REG_CPSR,0x12);u.reg_write(UC_ARM_REG_SP,0x41000);u.reg_write(UC_ARM_REG_CPSR,0xf3);u.reg_write(UC_ARM_REG_SP,0x51000);u.reg_write(UC_ARM_REG_PC,0x10001);u.reg_write(UC_ARM_REG_LR,0x10801)
 assert enter_irq(u) is None
 u.reg_write(UC_ARM_REG_CPSR,0x73);event=enter_irq(u);assert event and event['vector']=='0x20018' and u.reg_read(UC_ARM_REG_SPSR)==0x73
 u.emu_start(u.reg_read(UC_ARM_REG_PC)|int(thumb),0x10800,count=100)
 assert u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R4)==7
 assert u.reg_read(UC_ARM_REG_SP)==0x51000 and u.reg_read(UC_ARM_REG_CPSR)&0xff==0x73
 assert struct.unpack('<I',u.mem_read(0x30000,4))[0]==1
 results.append(dict(thumb_vector=thumb,masked_irq_deferred=True,handler_ran=True,original_thumb_program_resumed=True,banked_stack_restored=True))
Path('outputs/driver-port/cpu-experiments/arm-irq-entry-tests.json').write_text(json.dumps(dict(passed=True,cases=results,scope='ARMv7 exception entry/return fixtures, not physical IRQ signaling'),indent=2));print('ARM and Thumb IRQ vectors return to the interrupted program correctly')
