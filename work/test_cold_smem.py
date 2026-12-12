import sys,pickle,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_cold_smem import *
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=ColdSmem();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x91920000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('1b68012b12d0'));u.reg_write(UC_ARM_REG_R3,va+0xc0);u.emu_start(0x10001,0x10006,count=3);assert u.reg_read(UC_ARM_REG_R3)==0 and u.reg_read(UC_ARM_REG_PC)==0x10006
 assert pickle.loads(pickle.dumps(m)).record['initialized']==0
 for call in (lambda:m.read(None,0x5c4,4,None),lambda:m.read(None,0xc0,1,None),lambda:m.write(None,0xc0,4,1,None)):
  try:call()
  except RuntimeError:pass
  else:raise AssertionError('Unknown SMEM operation accepted')
print('PASS: native direct/translated uninitialized-heap branch, persistence, no ready flag and unknown/peer-write guards')

for offset in (0x5b0,0x5c0,0x1ae0,0x1b60):assert m.read(None,offset,4,None)==0
assert m.read_high(None,0xae0,4,None)==0
