import sys
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
for name,model in [('a8',UC_CPU_ARM_CORTEX_A8),('a9',UC_CPU_ARM_CORTEX_A9),('a15',UC_CPU_ARM_CORTEX_A15)]:
 u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(model)
 print(name,'MIDR',hex(u.cpr_read(15,0,0,0,0,0,False)),'MMFR2',hex(u.cpr_read(15,0,0,1,6,0,False)),'MMFR3',hex(u.cpr_read(15,0,0,1,7,0,False)))
