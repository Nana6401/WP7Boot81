"""Original donor TSENS configuration RMW, direct/translated MMIO and guards."""
import sys,struct
sys.path[:0]=['work','work/analysis-deps']
import pefile
from unicorn import *
from unicorn.arm_const import *
from armv7_mmu import build_identity,install_cpu
from qcom_tsens import Tsens
donor=pefile.PE('outputs/extracted/lumia520-mainos/Windows/system32/DRIVERS/QCpep8930.sys')
assert donor.get_data(0xd40f8,8)==bytes.fromhex('01469b2363f30701')
for translated in [False,True]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x50000)
 image=0x10000000;u.mem_map(image,0xdc000);u.mem_write(image,donor.get_memory_mapped_image())
 model=Tsens(lambda:0,0,0xff00ff00,[114]*10,status_control=15)
 u.mmio_map(0x900000,0x4000,lambda u,o,s,d:model.read(o,s),None,lambda u,o,s,v,d:model.write(o,v,s),None)
 virtual=0xffd00000 if translated else 0x900000
 if translated:
  tables,_=build_identity([(0x10000,0x50000),(image,0xdc000),(virtual,0x4000)],0x40000);u.mem_write(0x40000,tables)
  for off in range(0,0x4000,4096):
   va=virtual+off;first=struct.unpack('<I',u.mem_read(0x40000+(va>>20)*4,4))[0];pte=(first&~1023)+((va>>12)&255)*4;u.mem_write(pte,struct.pack('<I',0x900000+off|0x97))
  install_cpu(u,0x40000)
 u.mem_write(0x20000,struct.pack('<I',virtual));u.reg_write(UC_ARM_REG_R10,0x20000);u.reg_write(UC_ARM_REG_SP,0x30000)
 before=(model.control,model.threshold,model.status_control,list(model.codes),model.ready_at)
 u.emu_start(image+0xd40ea|1,image+0xd410a,count=100)
 assert u.reg_read(UC_ARM_REG_PC)==image+0xd410a and u.reg_read(UC_ARM_REG_SP)==0x30000
 assert model.config==0x9b and model.record['reads']==1 and model.record['writes']==1
 assert before==(model.control,model.threshold,model.status_control,list(model.codes),model.ready_at)
 assert model.read(0x3640)==0x9b and not model.ready()
 for bad in [1,0x9a,0x100,0x19b,0xffffffff]:
  try:model.write(0x3640,bad);raise AssertionError('Accepted unsupported config')
  except RuntimeError:pass
  assert model.config==0x9b
 model.control=0x04041ff9
 try:model.write(0x3640,0);raise AssertionError('Accepted active reconfiguration')
 except RuntimeError:pass
 assert model.config==0x9b
 try:model.read(0x3644);raise AssertionError('Accepted unknown offset')
 except RuntimeError:pass
print('PASS: original donor read/BFI/store sequence with direct and translated MMIO; state preservation and strict configuration guards')
