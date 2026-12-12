import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');import pefile
from unicorn import *
from unicorn.arm_const import *
p=pefile.PE('outputs/extracted/lumia520-mainos/Windows/System32/ntoskrnl.exe');cases=[]
for rva,original,replacement in [(0xa6afe,'08ee530f','08ee570f'),(0xa6b20,'08ee133f','08ee173f')]:
 assert p.get_data(rva,4).hex()==original
 for cpu,name in [(UC_CPU_ARM_CORTEX_A8,'cortex-a8'),(UC_CPU_ARM_CORTEX_A15,'cortex-a15')]:
  for code,kind in [(original,'broadcast'),(replacement,'local')]:
   u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(cpu);u.mem_map(0x10000,4096);u.mem_write(0x10000,bytes.fromhex(code));error=None
   try:u.emu_start(0x10001,0x10004,count=1)
   except UcError as e:error=str(e)
   assert (error is None)==(kind=='local' or name=='cortex-a15')
   cases.append(dict(rva=hex(rva),cpu=name,operation=kind,bytes=code,error=error))
Path('outputs/driver-port/tlbi-instruction-controls.json').write_text(json.dumps(dict(scope='Instruction acceptance controls only, not a TLB coherence/translation correctness test',cases=cases),indent=2));print('8 original/replacement instruction controls passed')
