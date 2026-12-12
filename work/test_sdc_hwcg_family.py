"""Native donor RMW for the five documented SDC HCLK HWCG controls."""
import sys
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from donor_virtual_platform import install
from gicv2_model import GicV2
from instruction_clock import InstructionClock
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/DRIVERS/QCpep8930.sys')
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
u.mem_map(0x10000,0x30000);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image())
g=dict(u=u,instruction_clock=InstructionClock(),gic_model=GicV2(1));install(g)
for i in range(5):
 off=0x2820+i*0x20
 u.reg_write(UC_ARM_REG_R5,0x900000+off);u.reg_write(UC_ARM_REG_R4,0x40);u.reg_write(UC_ARM_REG_SP,0x30000)
 u.emu_start(0x41e25d,0x41e26c,count=100)
 assert g['gcc_config_model'].values[off]==0x40 and u.reg_read(UC_ARM_REG_PC)==0x41e26c
 try:g['gcc_config_model'].write(off,0x80)
 except RuntimeError:pass
 else:raise AssertionError('Unsupported fields accepted')
assert not any(g['gic_model'].pending)
assert not g['rpm_model'].record['transactions']
print('PASS: original read/OR/store across all five SDC HCLK controls; HWCG bit only, no fabricated IRQ, unsupported fields rejected')
