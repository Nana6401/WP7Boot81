import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from unicorn import *
from unicorn.arm_const import *
import pefile
c=InstructionClock();m=MmccConfig(c.now)
for divider in range(1,17):
 m.access(0x11c,4,True,(divider-1)<<12);m.access(0xcc,4,True,5);c.advance_instructions(1000)
 assert m.access(0x1e8,4)==0xfffffffd and m.dsi_escape_clock.record['nominal_hz']==27000000//divider
 before=dict(m.registers)
 try:m.access(0x11c,4,True,0);raise AssertionError('Active divider changed')
 except RuntimeError:pass
 assert before==m.registers;m.access(0xcc,4,True,0)
for value in [1,0x10000,0xffffffff]:
 try:m.access(0x11c,4,True,value);raise AssertionError('Unsupported source/field accepted')
 except RuntimeError:pass
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x12000,struct.pack('<5I',2,2,0,0,0));u.mmio_map(BASE,4096,m.read,None,m.write,None)
for r,v in [(UC_ARM_REG_R4,0x12000),(UC_ARM_REG_R7,0),(UC_ARM_REG_R8,BASE)]:u.reg_write(r,v)
u.emu_start(0x41feb9,0x41ff08,count=100);assert m.registers[0x11c]==0x1000
m.access(0xcc,4,True,5);c.advance_instructions(1000);assert m.access(0x1e8,4)==0xfffffffd and m.dsi_escape_clock.record['nominal_hz']==13500000
print('PASS: original donor PXO/2 programming; all16 derived dividers; active writes/reserved sources rejected atomically')
