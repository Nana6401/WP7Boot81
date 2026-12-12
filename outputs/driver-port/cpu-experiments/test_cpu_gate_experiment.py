from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
path=Path('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');p=pefile.PE(str(path));base=p.OPTIONAL_HEADER.ImageBase;image=p.get_memory_mapped_image();results=[]
gates=[(0x239186,0x23918a,0x30000),(0x239196,0x23919a,0x2000),(0x2391a6,0x2391aa,0x100000),(0x2391ca,0x2391cc,0x10),(0x2391d8,0x2391da,4)]
for cmp,gate,minimum in gates:
 for value in [minimum-1,minimum,minimum+1]:
  for skip in [False,True]:
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(base,(len(image)+4095)&~4095);u.mem_write(base,image);u.reg_write(UC_ARM_REG_R3,value);rejected=[]
   def reject(uc,address,size,user):rejected.append(address);uc.emu_stop()
   for target in [0x23a8e8,0x23a8fa]:u.hook_add(UC_HOOK_CODE,reject,begin=base+target,end=base+target)
   if skip:
    def bypass(uc,address,size,user):uc.reg_write(UC_ARM_REG_PC,(address+4)|1)
    u.hook_add(UC_HOOK_CODE,bypass,begin=base+gate,end=base+gate)
   u.emu_start((base+cmp)|1,base+gate+4,count=10)
   passed=u.reg_read(UC_ARM_REG_PC)==base+gate+4;assert passed==(skip or value>=minimum)
   assert bytes(u.mem_read(base+gate,4))==p.get_data(gate,4)
   results.append(dict(gate=hex(gate),value=hex(value),bypass=skip,passed_gate=passed))
assert hashlib.sha256(path.read_bytes()).hexdigest()=='50f0a82f68e6e17d155edad37d6a9607e3dfa60ebca11c8c55794da7c834756a'
Path('outputs/driver-port/cpu-gate-experiment-tests.json').write_text(json.dumps(dict(scope='30 original compare/branch executions; emulator PC bypass only, no kernel bytes changed',passed=True,cases=results),indent=2));print('30 compare/branch controls passed; donor hash unchanged')
