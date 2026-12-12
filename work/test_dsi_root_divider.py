import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from unicorn import *
from unicorn.arm_const import *
import pefile
c=InstructionClock();m=MmccConfig(c.now)
for div in range(1,5):
 ns=(div-1)<<14;m.access(0x54,4,True,ns);m.access(0x4c,4,True,5);c.advance_instructions(1000)
 assert m.access(0x1d0,4)==0xfffffffb and m.dsi_pxo_clock.record['nominal_hz']==27000000//div
 m.access(0x54,4,True,ns|0x80);assert m.access(0x1d0,4)==0xfffffffb;m.access(0x54,4,True,ns)
 before=dict(m.registers)
 try:m.access(0x54,4,True,ns^0x4000);raise AssertionError('Changed active predivider')
 except RuntimeError:pass
 assert before==m.registers;m.access(0x4c,4,True,0)
for off,val in [(0x54,1),(0x54,0x10000),(0x50,1)]:
 before=dict(m.registers)
 try:m.access(off,4,True,val);raise AssertionError('Accepted unmodeled source or M/N')
 except RuntimeError:pass
 assert before==m.registers
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x12000,struct.pack('<5I',2,2,0,0,0));u.mmio_map(BASE,4096,m.read,None,m.write,None)
for r,v in [(UC_ARM_REG_R4,0),(UC_ARM_REG_R5,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,5),(UC_ARM_REG_R9,0),(UC_ARM_REG_R10,BASE)]:u.reg_write(r,v)
u.emu_start(0x41fb8d,0x41fc34,count=200);c.advance_instructions(1000)
assert m.registers[0x54]==0x4000 and m.registers[0x50]==0 and m.registers[0x4c]==5
assert m.access(0x1d0,4)==0xfffffffb and m.dsi_pxo_clock.record['nominal_hz']==13500000
print('PASS: original donor root PXO/2 stores and unused M/N reset pulse; all4 dividers; active predivider changes and nonzero M/N/source rejected')
