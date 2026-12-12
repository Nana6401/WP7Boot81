import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from mmcc_reset_lines import LINES,reset_snapshot
from unicorn import *
from unicorn.arm_const import *
import pefile
c=InstructionClock();m=MmccConfig(c.now);m.access(0xc0,4,True,0xff0005);c.advance_instructions(1000);assert m.access(0x1d0,4)==0xfffffbff
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced34,struct.pack('<I',BASE));u.mmio_map(BASE,4096,m.read,None,m.write,None);u.reg_write(UC_ARM_REG_R5,0x4ced34);u.reg_write(UC_ARM_REG_SP,0x30000)
u.emu_start(0x4225c7,0x42268c,count=300);assert u.reg_read(UC_ARM_REG_PC)==0x42268c
assert m.registers[0x208]==0x2000 and m.registers[0x20c]==8 and m.record['reset_lines']==reset_snapshot(m.registers)
assert m.record['reset_lines']['dsi2_core'] and m.access(0x1d0,4)==0xfffffbff
for off,value in [(0x208,1<<31),(0x20c,1<<31),(0x210,1<<23)]:
 before=dict(m.registers)
 try:m.access(off,4,True,value);raise AssertionError('Unknown reset accepted')
 except RuntimeError:pass
 assert before==m.registers
for off in [0x208,0x20c,0x210]:m.access(off,4,True,0)
assert not any(m.record['reset_lines'].values())
print('PASS: original native reset-assert sequence; reset state follows controls; clock gates stay independent; unknown reset bits rejected and deassertion creates no engine completion')
