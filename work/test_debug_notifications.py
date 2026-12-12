import sys,json
from pathlib import Path
sys.path.insert(0,'work');sys.path.insert(0,'work/analysis-deps')
from unicorn import *
from unicorn.arm_const import *
from debug_notifications import handle_symbol_notification,SIGNATURE
results=[]
for service in [4,3,0,1,2,5]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,4096);u.mem_write(0x10000,SIGNATURE);u.reg_write(UC_ARM_REG_LR,0x10101);u.reg_write(UC_ARM_REG_R2,service);u.reg_write(UC_ARM_REG_R0,0x12345678);events=[]
 def invalid(uc,data):
  e=handle_symbol_notification(uc,0x10000,lambda u,a,n:bytes(u.mem_read(a,n)))
  if e:events.append(e)
  return bool(e)
 u.hook_add(UC_HOOK_INSN_INVALID,invalid)
 try:u.emu_start(0x10001,0x10100,count=10);failed=False
 except UcError as e:assert e.errno==UC_ERR_INSN_INVALID;failed=True
 assert failed==(service not in (3,4)) and len(events)==(1 if service in (3,4) else 0)
 assert u.reg_read(UC_ARM_REG_R0)==0x12345678
 if service in (3,4):assert u.reg_read(UC_ARM_REG_PC)==0x10100
 results.append(dict(service=service,consumed=bool(events),r0_preserved=True))
Path('outputs/verification/debug-notification-tests.json').write_text(json.dumps(dict(passed=True,cases=results),indent=2));print('Symbol load/unload notifications consumed; other traps rejected')
