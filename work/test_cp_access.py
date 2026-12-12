import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
code=bytes.fromhex('11ee502f43f4700301ee503fbff36f8f11ee501f')
results=[]
for nsacr in [0,0xc00]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,code)
 u.cpr_write(15,0,1,1,2,0,False,nsacr)
 u.emu_start(0x10001,0x10000+len(code),count=20)
 actual=u.reg_read(UC_ARM_REG_R1);assert actual==(0xf00000 if nsacr else 0)
 results.append(dict(nsacr=hex(nsacr),cpacr_after_guest_write=hex(actual)))
Path('outputs/driver-port/firmware-vfp-access-tests.json').write_text(json.dumps(dict(scope='Isolated Cortex-A8 emulator coprocessor access permission controls; not physical measurements',passed=True,cases=results),indent=2))
print('Two firmware permission controls passed')
