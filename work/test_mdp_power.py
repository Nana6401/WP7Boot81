import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from unicorn import *
from unicorn.arm_const import *
import pefile
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
for rail in [False,True]:
 c=InstructionClock();m=MmccConfig(c.now);m.display_power.rail_available=rail
 m.access(0x190,4,True,0x21f);c.advance_wait(10000);assert m.access(0x1a4,4)==0
 m.access(0x190,4,True,0x11f);assert m.access(0x1a4,4)==0;c.advance_wait(1999);assert m.access(0x1a4,4)==0;c.advance_wait(1)
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced34,struct.pack('<I',BASE));u.mmio_map(BASE,4096,m.read,None,m.write,None);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001)
 u.emu_start(0x422c39,0x10000,count=100);assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_R0)==int(rail)
 m.access(0x190,4,True,0x33f);assert m.display_power.record['clamped'] and m.display_power.record['retention'] and m.access(0x1a4,4)==(0x10 if rail else 0)
 m.access(0x190,4,True,0x1f);assert m.access(0x1a4,4)==0
 before=dict(m.registers)
 try:m.access(0x190,4,True,0x40);raise AssertionError('Unknown power bit accepted')
 except RuntimeError:pass
 assert before==m.registers
print('PASS: exact donor VDD_MDP predicate; timed power and missing-rail negative; retention/clamp separate from power and no engine completion; unknown power bits rejected')
