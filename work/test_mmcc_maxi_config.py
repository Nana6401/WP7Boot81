import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_mmcc_config import MmccConfig,BASE,MASKS
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');assert MASKS[0x18]==0x3aff9
for translated in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);image=0x10000000
 u.mem_map(image,0xdc000);u.mem_write(image,p.get_memory_mapped_image());m=MmccConfig();m.registers[0x18]=0x7f8;u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x86c00000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(image,0xdc000),(va,4096)],0x40000);u.mem_write(0x40000,tables)
  first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 for field in [1,1<<11,1<<13,1<<15,1<<16,1<<17]:
  for start,end,expected in [(0x24412,0x24422,0x7f8|field),(0x243fc,0x2440c,0x7f8)]:
   u.reg_write(UC_ARM_REG_R5,va+0x18);u.reg_write(UC_ARM_REG_R6,field);u.reg_write(UC_ARM_REG_SP,0x30000)
   u.emu_start(image+start|1,image+end,count=64);assert u.reg_read(UC_ARM_REG_PC)==image+end and u.reg_read(UC_ARM_REG_SP)==0x30000 and m.registers[0x18]==expected
 for bit in [1,2,12,14,18,19,21,22,23,24,25,31]:
  before=dict(m.registers)
  try:m.access(0x18,4,True,m.registers[0x18]|1<<bit);raise AssertionError('Accepted unsupported bit')
  except RuntimeError:pass
  assert m.registers==before
print('PASS: 24 original donor set/clear RMW sequences for six passive MAXI fields, direct/translated; branch-enable and unknown fields rejected')
