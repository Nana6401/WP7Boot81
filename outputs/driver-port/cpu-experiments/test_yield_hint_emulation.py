import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
results=[]
for kind in ['original','nop-control','emulated-hint']:
 code=bytes.fromhex(('00bf' if kind=='nop-control' else '10bf')+'01207047');u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,code);u.reg_write(UC_ARM_REG_LR,0x10801);hits=[]
 if kind=='emulated-hint':
  def hint(uc,address,size,user):hits.append(address);uc.reg_write(UC_ARM_REG_PC,(address+2)|1)
  u.hook_add(UC_HOOK_CODE,hint,begin=0x10000,end=0x10000)
 error=None
 try:u.emu_start(0x10001,0x10800,count=10)
 except UcError as e:error=str(e)
 if kind=='original':assert error and u.reg_read(UC_ARM_REG_PC)==0x10002
 else:assert error is None and u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R0)==1
 if kind=='emulated-hint':assert hits==[0x10000] and bytes(u.mem_read(0x10000,len(code)))==code
 results.append(dict(kind=kind,error=error,pc=hex(u.reg_read(UC_ARM_REG_PC)),r0=u.reg_read(UC_ARM_REG_R0),cpsr=u.reg_read(UC_ARM_REG_CPSR),hint_executions=len(hits)))
assert results[1]['cpsr']==results[2]['cpsr']
Path('outputs/driver-port/cpu-experiments/yield-hint-tests.json').write_text(json.dumps(dict(passed=True,scope='Single-vCPU Unicorn YIELD hint compatibility control; no kernel bytes or timer values changed',cases=results),indent=2));print('Original failure reproduced; hint hook matches NOP control')
