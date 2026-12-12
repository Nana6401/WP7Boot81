import sys,pickle,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_gsbi_config import *
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=GsbiConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x9191a000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('1a601a687047'));u.reg_write(UC_ARM_REG_R3,va);u.reg_write(UC_ARM_REG_LR,0x10801)
 for value in (0x20,0x30,0x40,0x60,0):
  u.reg_write(UC_ARM_REG_R2,value);u.emu_start(0x10001,0x10800,count=3);assert u.reg_read(UC_ARM_REG_R2)==value and m.control==value
 assert pickle.loads(pickle.dumps(m)).control==m.control
 for args in ((4,4,False,0),(0,1,True,0),(0,4,True,1),(0,4,True,0x70)):
  try:m.access(*args)
  except RuntimeError:pass
  else:raise AssertionError(args)
print('PASS: native direct/translated GSBI protocol readback, persistence and unsupported register/width/field guards')
