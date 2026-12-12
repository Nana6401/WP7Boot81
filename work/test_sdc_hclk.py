import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from donor_gcc_config import GccConfig
from qcom_tsens import Tsens
from gcc_sdc_hclk import CONTROLS
t=[0];m=GccConfig(Tsens(lambda:t[0],0,0xff00ff00,[114]*10))
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('016002687047'))
u.mmio_map(0x900000,0x4000,lambda u,o,s,d:m.read(o),None,lambda u,o,s,v,d:m.write(o,v),None)
for off,bit in CONTROLS.items():
 u.reg_write(UC_ARM_REG_R0,0x900000+off);u.reg_write(UC_ARM_REG_R1,0x50);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=3)
 assert u.reg_read(UC_ARM_REG_R2)==0x50 and m.read(0x2fc8)&(1<<bit)
 t[0]+=999;assert m.read(0x2fc8)&(1<<bit)
 t[0]+=1;assert not m.read(0x2fc8)&(1<<bit)
 m.write(off,0x40);assert not m.read(0x2fc8)&(1<<bit)
 t[0]+=1000;assert m.read(0x2fc8)&(1<<bit)
 for value in (1,0x80,0xffffffff):
  before=dict(m.values)
  try:m.write(off,value)
  except RuntimeError:pass
  else:raise AssertionError('unsupported fields accepted')
  assert before==m.values
try:m.write(0x2fc8,0)
except RuntimeError:pass
else:raise AssertionError('status write accepted')
m.sdc_hclk.parent_available=False;m.write(0x2820,0x50);t[0]+=1000;assert m.read(0x2fc8)&(1<<11)
print('PASS: native SDC gate stores/readback, all five halt bits, timing, parent loss, invalid fields/status protection')
