import sys
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from qcom_mmcc_config import MmccConfig,BASE
from mmcc_disabled_pll import ROOTS
m=MmccConfig();u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('11607047'));u.mmio_map(BASE,4096,m.read,None,m.write,None)
before=dict(m.registers)
for b in ROOTS:
 for off,val in [(4,0x31024),(8,1),(12,9),(16,0xc00000),(0,0x104800)]:
  u.reg_write(UC_ARM_REG_R2,BASE+b+off);u.reg_write(UC_ARM_REG_R1,val);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2)
  assert m.access(b+off,4)==val and m.access(b+24,4)==0
 for off,val in [(0,7),(20,1),(24,0),(4,0x80000000)]:
  snapshot=dict(m.pll_model.values)
  try:m.access(b+off,4,True,val);raise AssertionError('Unsupported PLL write accepted')
  except RuntimeError:pass
  assert snapshot==m.pll_model.values
assert before==m.registers
print('PASS: native MMCC PLL1/3 parameter stores; no lock for unvoted FSM; activation/test/status/reserved writes rejected; existing MMCC state preserved')
