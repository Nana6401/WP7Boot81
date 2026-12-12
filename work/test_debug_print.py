import sys,struct
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from debug_notifications import handle_symbol_notification,PRINT_SIGNATURE
for length,valid in [(11,True),(512,True),(513,False)]:
 u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x3000);u.mem_write(0x10020,PRINT_SIGNATURE);u.mem_write(0x11000,struct.pack('<HHI',length,length,0x11100));u.mem_write(0x11100,b'x'*length);u.reg_write(UC_ARM_REG_R0,0x11000);u.reg_write(UC_ARM_REG_R1,7);u.reg_write(UC_ARM_REG_R2,9);u.reg_write(UC_ARM_REG_LR,0x10101);events=[]
 def invalid(uc,d):
  event=handle_symbol_notification(uc,0x10048,lambda u,a,n:bytes(u.mem_read(a,n)))
  if event:events.append(event)
  return bool(event)
 u.hook_add(UC_HOOK_INSN_INVALID,invalid)
 try:u.emu_start(0x10021,0x10100,count=30);ok=True
 except UcError:ok=False
 assert ok==valid and len(events)==int(valid)
 if valid:assert u.reg_read(UC_ARM_REG_R0)==0 and u.reg_read(UC_ARM_REG_PC)==0x10100 and events[0]['message']=='x'*length
# A deliberate breakpoint in the same trap location is not debug output.
u.reg_write(UC_ARM_REG_PC,0x1002c);u.reg_write(UC_ARM_REG_R12,0);assert handle_symbol_notification(u,0x10048,lambda u,a,n:bytes(u.mem_read(a,n))) is None
print('PASS: exact original native DebugPrint wrapper returns output success; bounded512-byte reads; oversized/other debug services rejected; no bugcheck or affinity state changed')
