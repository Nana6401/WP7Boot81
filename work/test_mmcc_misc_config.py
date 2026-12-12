import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig,BASE,MASKS
from unicorn import *
from unicorn.arm_const import *
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('02680a4302607047'));m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
cases=0
for off in [0x58,0x5c]:
 for bit in range(32):
  if not MASKS[off]&1<<bit:continue
  u.reg_write(UC_ARM_REG_R0,BASE+off);u.reg_write(UC_ARM_REG_R1,1<<bit);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=4);cases+=1
 assert m.registers[off]==MASKS[off]
 for bit in ([0,2,4,6] if off==0x58 else [11,24,31]):
  before=dict(m.registers)
  try:m.access(off,4,True,m.registers[off]|1<<bit);raise AssertionError('Accepted active/reserved MISC bit')
  except RuntimeError:pass
  assert m.registers==before
try:m.access(0x1cc,4);raise AssertionError('Accepted clock status')
except RuntimeError:pass
print('PASS:',cases,'native MISC configuration field RMW controls; active DSI/VSYNC/HDMI fields and status rejected')
