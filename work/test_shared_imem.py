import sys,struct,pickle
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_shared_imem import SharedImem,BASE
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/DRIVERS/qccdi8930.sys')
assert p.get_data(0x2d28,2)==bytes.fromhex('2368')
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=SharedImem();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x86e04000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,p.get_data(0x2d28,2)+bytes.fromhex('7047'));u.reg_write(UC_ARM_REG_R4,va+0xc);u.reg_write(UC_ARM_REG_LR,0x10801)
 for offset in (0,0xc):
  u.reg_write(UC_ARM_REG_R4,va+offset)
  for value in (0,0x12345678):
   m.access(offset,4,True,value);u.emu_start(0x10001,0x10800,count=2);assert u.reg_read(UC_ARM_REG_R3)==value
 assert pickle.loads(pickle.dumps(m)).words==m.words
 before=dict(m.words)
 for off,size in ((4,4),(8,4),(0xc,1),(0xd,4)):
  try:m.access(off,size)
  except RuntimeError:pass
  else:raise AssertionError('Unlisted IMEM access accepted')
 assert m.words==before
print('PASS: original qccdi load direct/translated, retained word readback/persistence and unknown-offset/width rejection')
