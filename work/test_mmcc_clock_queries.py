import sys
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig,BASE,READ_ONLY_CONFIG
from unicorn import *
from unicorn.arm_const import *
m=MmccConfig();assert 0x22c in READ_ONLY_CONFIG and 0x230 in READ_ONLY_CONFIG and 0x234 in READ_ONLY_CONFIG
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('10687047'));u.mmio_map(BASE,4096,m.read,None,m.write,None)
for off in READ_ONLY_CONFIG:
 u.reg_write(UC_ARM_REG_R2,BASE+off);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2);assert u.reg_read(UC_ARM_REG_R0)==0
 for value in [0,1,4,0xffffffff]:
  before=dict(m.registers)
  try:m.access(off,4,True,value);raise AssertionError('Accepted write to query-only configuration')
  except RuntimeError:pass
  assert before==m.registers
assert m.access(0x334,4)==0 and m.access(0x350,4)==0 # Explicit disabled PLL models, not unknown reads.
for off in [0x318,0x354,0x1c8,0x1d8]:
 try:m.access(off,4);raise AssertionError('Accepted unknown/PLL/status read')
 except RuntimeError:pass
print('PASS:',len(READ_ONLY_CONFIG),'native MMCC query-only fields; every write and unmodeled status/PLL read rejected')
