import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
for code in ['08ee733f','08ee773f','08ee173f']:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex(code))
 try:u.emu_start(0x10001,0x10004,count=1);print(code,'accepted')
 except UcError as e:print(code,str(e))
u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
try:u.cpr_write(15,0,8,7,0,0,False,0);print('CPR TLBIALL accepted')
except UcError as e:print('CPR TLBIALL error',str(e))
