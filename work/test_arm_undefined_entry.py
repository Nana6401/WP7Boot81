import sys,json
from pathlib import Path
sys.path.insert(0,'work/analysis-deps');sys.path.insert(0,'work')
from unicorn import *
from unicorn.arm_const import *
from arm_undefined_entry import enter_divide_udf,CONTEXT
from debug_notifications import handle_symbol_notification

results=[]
for mode in [0x13,0x1f]:
 for thumb_vector in [False,True]:
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
  u.mem_map(0x10000,4096);u.mem_map(0x20000,4096)
  u.mem_write(0x10000,CONTEXT);u.mem_write(0x20004,bytes.fromhex('5540a0e30ef0b0e1'))
  u.cpr_write(15,0,12,0,0,0,False,0x20000)
  s=u.cpr_read(15,0,1,0,0,0,False)&~((1<<13)|(1<<30)|(1<<25))
  if thumb_vector:s|=1<<30
  u.cpr_write(15,0,1,0,0,0,False,s)
  old=mode|32|0x60000000
  u.reg_write(UC_ARM_REG_CPSR,old);u.reg_write(UC_ARM_REG_LR,0x12345678)
  u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_R1,0x80000000)
  u.reg_write(UC_ARM_REG_PC,0x10009)
  event=handle_symbol_notification(u,0x10008+0x21548-0x4cd304,lambda u,a,n:bytes(u.mem_read(a,n)))
  assert event and event['kind']=='architectural_undefined_entry'
  assert u.reg_read(UC_ARM_REG_CPSR)&31==0x1b
  assert bool(u.reg_read(UC_ARM_REG_CPSR)&32)==thumb_vector
  assert u.reg_read(UC_ARM_REG_SPSR)==old and u.reg_read(UC_ARM_REG_LR)==0x1000a
  assert u.reg_read(UC_ARM_REG_PC)==0x20004 and u.reg_read(UC_ARM_REG_R0)==0 and u.reg_read(UC_ARM_REG_R1)==0x80000000
  if not thumb_vector:
   u.emu_start(0x20004,0x1000a,count=2)
   assert u.reg_read(UC_ARM_REG_PC)==0x1000a and u.reg_read(UC_ARM_REG_CPSR)==old
   assert u.reg_read(UC_ARM_REG_LR)==0x12345678 and u.reg_read(UC_ARM_REG_R4)==0x55
   # Exercise the public Unicorn invalid-instruction hook, not only a direct
   # adapter call. Its True result must restart at the guest vector.
   u.reg_write(UC_ARM_REG_PC,0x10009);seen=[]
   def invalid(uc,data):
    e=enter_divide_udf(uc,0x10008,lambda cpu,a,n:bytes(cpu.mem_read(a,n)))
    if e:seen.append(e)
    return bool(e)
   u.hook_add(UC_HOOK_INSN_INVALID,invalid)
   u.emu_start(0x10009,0x1000a,count=4)
   assert len(seen)==1 and u.reg_read(UC_ARM_REG_PC)==0x1000a
   assert u.reg_read(UC_ARM_REG_R0)==0 and u.reg_read(UC_ARM_REG_LR)==0x12345678
  results.append(dict(source_mode=mode,thumb_vector=thumb_vector,banked_state_correct=True,native_return_tested=not thumb_vector))
 # Refuse changed context and a different UDF address without mutation.
 u.reg_write(UC_ARM_REG_CPSR,old);u.reg_write(UC_ARM_REG_PC,0x10009)
 u.mem_write(0x10008,b'\xf8\xde');before=(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR))
 assert enter_divide_udf(u,0x10008,lambda u,a,n:bytes(u.mem_read(a,n))) is None
 assert before==(u.reg_read(UC_ARM_REG_PC),u.reg_read(UC_ARM_REG_CPSR))
Path('outputs/verification/undefined-entry-controls-20261119.json').write_text(json.dumps(dict(passed=True,cases=results,changed_signature_rejected=True),indent=2))
print('UND bank, vector, flags and native exception return controls passed')
