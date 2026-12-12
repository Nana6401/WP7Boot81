from pathlib import Path
import sys,json
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');image=p.get_memory_mapped_image();base=p.OPTIONAL_HEADER.ImageBase
results=[]
for name,cpu in [('cortex-a8',UC_CPU_ARM_CORTEX_A8),('cortex-a9',UC_CPU_ARM_CORTEX_A9),('cortex-a15',UC_CPU_ARM_CORTEX_A15)]:
 u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.ctl_set_cpu_model(cpu);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image)
 rejected=[]
 def stop(uc,address,size,data):rejected.append(hex(address-base));uc.emu_stop()
 u.hook_add(UC_HOOK_CODE,stop,begin=base+0x23a8fa,end=base+0x23a8fa)
 mmfr2=u.cpr_read(15,0,0,1,6,0,False);mmfr3=u.cpr_read(15,0,0,1,7,0,False)
 u.emu_start(base+0x23917f,base+0x2391ae,count=1000)
 passed=u.reg_read(UC_ARM_REG_PC)==base+0x2391ae
 expected=((mmfr2>>16)&15)>=3 and ((mmfr3>>12)&15)>=2 and ((mmfr3>>20)&15)>=1
 assert passed==expected
 results.append(dict(cpu=name,ID_MMFR2=hex(mmfr2),ID_MMFR3=hex(mmfr3),unified_TLB=(mmfr2>>16)&15,maintenance_broadcast=(mmfr3>>12)&15,coherent_walk=(mmfr3>>20)&15,original_kernel_gates_pass=passed,rejection_target=rejected))
assert [r['original_kernel_gates_pass'] for r in results]==[False,False,True]
report=dict(passed=True,scope='Original donor gate instructions executed in isolation; no CPU feature overrides or kernel patches; not Scorpion measurements',gates=[dict(kernel_rva='0x23918a',field='ID_MMFR2[19:16]',minimum=3),dict(kernel_rva='0x23919a',field='ID_MMFR3[15:12]',minimum=2),dict(kernel_rva='0x2391aa',field='ID_MMFR3[23:20]',minimum=1)],models=results)
Path('outputs/driver-port/cpu-feature-gates.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
