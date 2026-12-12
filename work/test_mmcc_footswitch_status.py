import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_mmcc_config import MmccConfig,BASE
from mmcc_footswitch_status import DOMAINS
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys');cases=0
for translated in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);image=0x400000
 u.mem_map(image,0xdc000);u.mem_write(image,p.get_memory_mapped_image());m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x86c00000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(image,0xdc000),(va,4096)],0x40000);u.mem_write(0x40000,tables)
  first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(image+0xced34,struct.pack('<I',va))
 for off,bit,rva in DOMAINS.values():
  for enabled in [False,True]:
   for a,b,r in DOMAINS.values():m.registers[a]=0
   # Stable-state fixture input, not a guest transition accepted by the model.
   m.registers[off]=0x100 if enabled else 0
   u.reg_write(UC_ARM_REG_SP,0x30000);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(image+rva|1,0x10100,count=40)
   assert u.reg_read(UC_ARM_REG_PC)==0x10100 and u.reg_read(UC_ARM_REG_R0)==int(enabled) and u.reg_read(UC_ARM_REG_SP)==0x30000;cases+=1
 for off in [0x188,0x19c]:
  m.registers[off]=0
  try:m.access(off,4,True,0x100);raise AssertionError('Accepted unimplemented power transition')
  except RuntimeError:pass
  assert m.registers[off]==0
 try:m.access(0x1a4,4,True,0);raise AssertionError('Accepted status write')
 except RuntimeError:pass
print('PASS:',cases,'original VPE/GRP3D/JPEG stable-state predicates, direct/translated; power transition and status writes rejected')
