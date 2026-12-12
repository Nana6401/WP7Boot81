import sys
sys.path[:0]=['work','work/analysis-deps']
from qcom_mmcc_config import MmccConfig,MASKS,BASE
from unicorn import *
from unicorn.arm_const import *
assert MASKS[0x30]==0x3fff
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex('02680a4302607047'))
m=MmccConfig();u.mmio_map(BASE,4096,m.read,None,m.write,None)
for bit in range(14):
 u.reg_write(UC_ARM_REG_R0,BASE+0x30);u.reg_write(UC_ARM_REG_R1,1<<bit);u.reg_write(UC_ARM_REG_LR,0x10101);u.emu_start(0x10001,0x10100,count=4)
 assert m.registers[0x30]==(1<<(bit+1))-1
for value in [1<<14,1<<18,0xffffffff]:
 before=dict(m.registers)
 try:m.access(0x30,4,True,value);raise AssertionError('Accepted unsupported SAXI field')
 except RuntimeError:pass
 assert m.registers==before
print('PASS: native SAXI configuration RMW for 14 reference fields; out-of-profile bits rejected')
