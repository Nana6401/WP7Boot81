import sys,pickle,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_slimbus_config import *
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=SlimbusConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);u.mmio_map(BASE+4096,4096,m.read_high,None,m.write_high,None);va=0x91b21000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,8192)],0x40000);u.mem_write(0x40000,tables)
  for off in (0,4096):
   v=va+off;first=struct.unpack('<I',u.mem_read(0x40000+(v>>20)*4,4))[0];pte=(first&~1023)+((v>>12)&255)*4;u.mem_write(pte,struct.pack('<I',(BASE+off)|0x97))
  install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('c2f810327047'));u.reg_write(UC_ARM_REG_R2,va);u.reg_write(UC_ARM_REG_R3,0xff000000);u.reg_write(UC_ARM_REG_LR,0x10801);u.emu_start(0x10001,0x10800,count=2);assert m.access(0x210,4)==0xff000000
 m.write_high(None,0x10,4,3,None);assert m.read_high(None,0x10,4,None)==3
 assert pickle.loads(pickle.dumps(m)).registers==m.registers
 for args in ((0x200,4,True,0x10),(0x230,4,True,1),(0x210,4,True,1),(0x210,1,False,0)):
  try:m.access(*args)
  except RuntimeError:pass
  else:raise AssertionError(args)
print('PASS: native direct/translated interrupt masks, second page/readback, persistence, no active transfer and unknown-field guards')

for off,value in ((0x200,1),(0x400,(10<<15)|(10<<7)|(1<<11)|3),(0x600,1),(0x1000,1)):
 m.access(off,4,True,value);assert m.access(off,4)==value
