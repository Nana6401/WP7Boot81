import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');from elftools.elf.elffile import ELFFile
from unicorn import *
from unicorn.arm_const import *
with open('work/kernel_chunk_control.o','rb') as f:code=ELFFile(f).get_section_by_name('.text').data()
results=[]
for chunk in [1,2,3,5,1000]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,code);u.reg_write(UC_ARM_REG_LR,0x10801);u.reg_write(UC_ARM_REG_PC,0x10000)
 for count in range(100):
  u.emu_start(u.reg_read(UC_ARM_REG_PC)|1,0x10800,count=chunk)
  if u.reg_read(UC_ARM_REG_PC)==0x10800:break
 else:raise AssertionError('No return')
 state=[u.reg_read(r) for r in [UC_ARM_REG_R0,UC_ARM_REG_R2,UC_ARM_REG_CPSR]];assert state[:2]==[3,2];results.append(dict(chunk_budget=chunk,state=state))
assert all(r['state']==results[0]['state'] for r in results)
Path('outputs/driver-port/cpu-experiments/kernel-chunk-controls.json').write_text(json.dumps(dict(passed=True,scope='Continuous versus chunked execution including splits inside Thumb IT blocks',cases=results),indent=2));print('Five kernel chunk continuation controls passed')
