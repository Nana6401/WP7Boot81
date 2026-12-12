import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
for name,code in [('yield','10bf01207047'),('nop','00bf01207047')]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex(code));u.reg_write(UC_ARM_REG_LR,0x10801)
 try:u.emu_start(0x10001,0x10800,count=10);print(name,'success',hex(u.reg_read(UC_ARM_REG_PC)))
 except UcError as e:print(name,str(e),hex(u.reg_read(UC_ARM_REG_PC)))
