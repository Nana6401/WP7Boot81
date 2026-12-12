import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from instruction_clock import InstructionClock
from qcom_mmcc_config import MmccConfig,BASE
from unicorn import *
from unicorn.arm_const import *
import pefile
c=InstructionClock();m=MmccConfig(c.now);m.access(0xc0,4,True,0xff0005);c.advance_instructions(1000)
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced34,struct.pack('<I',BASE));u.mem_write(0x12000,struct.pack('<5I',2,1,0,0,0));u.mmio_map(BASE,4096,m.read,None,m.write,None)
for obj in [0x4b3b18,0x4b3b64]:
 descriptor=struct.unpack('<I',u.mem_read(obj+8,4))[0]
 for at in (0,8,16,24,32):
  off=struct.unpack('<I',u.mem_read(descriptor+at,4))[0]
  if off:u.mem_write(descriptor+at,struct.pack('<I',BASE+off))
for bank in (1,0):
 u.reg_write(UC_ARM_REG_R1,0x12000);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001);u.emu_start(0x422001,0x10000,count=2000)
 assert u.reg_read(UC_ARM_REG_PC)==0x10000 and ((m.registers[0xc0]>>11)&1)==bank
 c.advance_instructions(1000)
 assert m.registers[0xd0]==0 and m.registers[0xc4]==m.registers[0xc8]==0 and m.access(0x1d0,4)==0xfffffbff
for off,value in [(0xc4,1),(0xc8,0x10000),(0xd0,0x80000000),(0xd0,8),(0xc0,0xff0105)]:
 before=dict(m.registers)
 try:m.access(off,4,True,value);raise AssertionError('Unsupported active/MND source change accepted')
 except RuntimeError:pass
 assert m.registers==before
print('PASS: complete original MDP programmer switches both PXO banks; inactive reset pulses preserved; active-bank/MND/source changes rejected atomically')
