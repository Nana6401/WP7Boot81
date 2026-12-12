import sys
sys.path[:0]=['work','work/analysis-deps']
from donor_gcc_config import GccConfig
from gcc_disabled_pll import PLLS
from qcom_tsens import Tsens
from unicorn import *
from unicorn.arm_const import *
m=GccConfig(Tsens(lambda:0,0,0xff00ff00,[114]*10));u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('10687047'));u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o),None,lambda u,o,s,v,d:m.write(o,v),None)
for base,status in PLLS.values():
 for off in [base,base+4,base+8,base+12,base+20,status]:
  u.reg_write(UC_ARM_REG_R2,0x900000+off);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=2);assert u.reg_read(UC_ARM_REG_R0)==0
  if off==status:
   try:m.write(off,0);raise AssertionError('Accepted status write')
   except RuntimeError:pass
 m.pll_model.values[base]=7
 try:m.read(status);raise AssertionError('Invented a lock result for an active PLL')
 except RuntimeError:pass
 m.pll_model.values[base]=0
 u.mem_write(0x10000,bytes.fromhex('11607047'));u.ctl_remove_cache(0x10000,0x10004)
 for off,value in [(base+4,0x4000042c if base==0x3160 else 0x31011),(base+8,4),(base+12,0x03400009 if base==0x3160 else 9),(base+16,0x3000),(base+20,0x010a5625 if base==0x3160 else 0xc00000),(base,0x30 if base==0x3160 else 0x104800)]:
  u.reg_write(UC_ARM_REG_R2,0x900000+off);u.reg_write(UC_ARM_REG_R1,value);u.emu_start(0x10001,0x10100,count=2);assert m.read(off)==value;assert m.read(status)==0
 for off,value in [(base,7),(base+4,0x80000000),(base+8,0x80000),(base+12,0x80000),(base+16,1),(base+20,0x80000000)]:
  before=dict(m.pll_model.values)
  try:m.write(off,value);raise AssertionError('Accepted activation or reserved bits')
  except RuntimeError:pass
  assert before==m.pll_model.values
 u.mem_write(0x10000,bytes.fromhex('10687047'));u.ctl_remove_cache(0x10000,0x10004)
print('PASS: native disabled PLL reads and parameter stores; activation/reserved/status writes rejected; parameter latches never assert lock')
