import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig,BASE
from mmcc_disabled_configs import BLOCKS
from unicorn import *
from unicorn.arm_const import *
import pefile
m=MmccConfig()
for cc,md,ns in BLOCKS.values():
 m.access(md,4,True,0);m.access(ns,4,True,0x80);m.access(ns,4,True,0)
 for off,value in [(cc,4),(md,1),(ns,1)]:
  before=dict(m.registers)
  try:m.access(off,4,True,value);raise AssertionError('Accepted clock enable, M/N or source')
  except RuntimeError:pass
  assert before==m.registers
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x400000,(p.OPTIONAL_HEADER.SizeOfImage+4095)&~4095);u.mem_write(0x400000,p.get_memory_mapped_image());u.mem_map(0x10000,0x30000);u.mem_write(0x4ced34,struct.pack('<I',BASE));u.mem_write(0x12000,struct.pack('<5I',2,1,0,0,0));u.mmio_map(BASE,4096,m.read,None,m.write,None)
obj=0x4b3be4;desc=struct.unpack('<I',u.mem_read(obj+8,4))[0]
for at in (0,8,16,24,32):
 off=struct.unpack('<I',u.mem_read(desc+at,4))[0]
 if off:u.mem_write(desc+at,struct.pack('<I',BASE+off))
for bank in (1,0):
 u.reg_write(UC_ARM_REG_R1,0x12000);u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10001);u.emu_start(0x422e35,0x10000,count=3000)
 assert u.reg_read(UC_ARM_REG_PC)==0x10000 and (m.registers[0xf8]>>13)&1==bank and m.registers[0x100]==1<<(30+bank)
 assert m.registers[0xfc]==m.registers[0x128]==0
print('PASS: native full VCODEC no-MND programmer both banks;9 finite disabled blocks; clock enable/source/MND writes remain rejected')
