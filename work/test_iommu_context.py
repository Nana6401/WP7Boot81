import sys,pickle,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_iommu_context import *
for translated in (False,True):
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000);m=IommuContext();u.mmio_map(BASE,4096,m.read,None,m.write,None);va=0x91000000 if translated else BASE
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(va,4096)],0x40000);u.mem_write(0x40000,tables);first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',BASE|0x97));install_cpu(u,0x40000)
 u.mem_write(0x10000,bytes.fromhex('c3f800287047'));u.reg_write(UC_ARM_REG_R3,va);u.reg_write(UC_ARM_REG_R2,0);u.reg_write(UC_ARM_REG_LR,0x10801);m.tlb[1]=2;u.emu_start(0x10001,0x10800,count=2);assert not m.tlb and m.record['invalidations']==1
 m.access(0x10,4,True,0x12340000);assert pickle.loads(pickle.dumps(m)).access(0x10,4)==0x12340000
 for args in ((0,4,True,1),(0x810,4,True,0),(0x800,4,False,0),(0x800,1,True,0)):
  try:m.access(*args)
  except RuntimeError:pass
  else:raise AssertionError(args)
 m.registers[0x20]=3;m.access(0x20,4,True,1);assert m.access(0x20,4)==2
print('PASS: native direct/translated invalidation, empty TLB, disabled configuration, fault clearing, persistence, active/V2P/width rejection')
