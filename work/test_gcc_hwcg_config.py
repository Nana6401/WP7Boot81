import sys
sys.path[:0]=['work','work/analysis-deps']
from donor_gcc_config import GccConfig
from gcc_hwcg_config import REGISTERS
from qcom_tsens import Tsens
from unicorn import *
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('02680a4302607047'));m=GccConfig(Tsens(lambda:0,0,0xff00ff00,[114]*10))
u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o),None,lambda u,o,s,v,d:m.write(o,v),None)
for off in REGISTERS:
 u.reg_write(UC_ARM_REG_R0,0x900000+off);u.reg_write(UC_ARM_REG_R1,0x40);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=4);assert m.values[off]==0x40
 for value in [0x10,0x50,0x80,0xffffffff]:
  before=dict(m.values)
  try:m.write(off,value);raise AssertionError('Accepted output enable/unsupported field')
  except RuntimeError:pass
  assert m.values==before
 m.write(off,0);assert m.read(off)==0
print('PASS:',len(REGISTERS),'native bit6-only GCC configuration sequences; branch enable and unsupported fields rejected')
