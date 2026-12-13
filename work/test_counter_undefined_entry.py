"""Architectural counter-UDF entry controls, using real Unicorn banked state."""
import sys
sys.path[:0]=['work','work/analysis-deps']
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_THUMB,UC_HOOK_INSN_INVALID
from unicorn.arm_const import *
from arm_undefined_entry import enter_counter_udf

read=lambda u,a,n:bytes(u.mem_read(a,n))
for source_mode in (0x10,0x13,0x1f):
 for thumb_vector in (False,True):
  u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
  u.mem_map(0x10000,4096);u.mem_map(0x20000,4096)
  u.mem_write(0x10000,bytes.fromhex('fade00bf'))
  u.mem_write(0x20004,bytes.fromhex('0ef0b0e1'))
  u.cpr_write(15,0,12,0,0,0,False,0x20000)
  s=u.cpr_read(15,0,1,0,0,0,False)&~((1<<13)|(1<<30)|(1<<25))
  u.cpr_write(15,0,1,0,0,0,False,s|((1<<30) if thumb_vector else 0))
  old=source_mode|32|0x60000140
  u.reg_write(UC_ARM_REG_CPSR,old);u.reg_write(UC_ARM_REG_PC,0x10001)
  u.reg_write(UC_ARM_REG_R0,0x12345678);u.reg_write(UC_ARM_REG_R1,0xabcdef01)
  u.reg_write(UC_ARM_REG_LR,0x13572468)
  e=enter_counter_udf(u,read)
  assert e and e['instruction']=='fade'
  assert u.reg_read(UC_ARM_REG_CPSR)&31==0x1b
  assert bool(u.reg_read(UC_ARM_REG_CPSR)&32)==thumb_vector
  assert u.reg_read(UC_ARM_REG_SPSR)==old and u.reg_read(UC_ARM_REG_LR)==0x10002
  assert u.reg_read(UC_ARM_REG_PC)==0x20004
  assert (u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1))==(0x12345678,0xabcdef01)
  if not thumb_vector:
   u.emu_start(0x20004,0x10002,count=1)
   assert u.reg_read(UC_ARM_REG_CPSR)==old and u.reg_read(UC_ARM_REG_LR)==0x13572468
   u.reg_write(UC_ARM_REG_PC,0x10001);events=[]
   def invalid(cpu,data):
    event=enter_counter_udf(cpu,read)
    if event:events.append(event)
    return bool(event)
   u.hook_add(UC_HOOK_INSN_INVALID,invalid)
   u.emu_start(0x10001,0x10002,count=2)
   assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10002
   assert (u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1))==(0x12345678,0xabcdef01)

for opcode in ('fbde','fcde','fdde','fede','ffde','00bf'):
 u.reg_write(UC_ARM_REG_CPSR,0x173);u.reg_write(UC_ARM_REG_PC,0x10001)
 u.mem_write(0x10000,bytes.fromhex(opcode));before=u.context_save()
 assert enter_counter_udf(u,read) is None
 assert u.reg_read(UC_ARM_REG_PC)==0x10000 and u.reg_read(UC_ARM_REG_CPSR)==0x173
for cpsr in (0x153,0x17b,0x573):
 u.mem_write(0x10000,bytes.fromhex('fade'));u.reg_write(UC_ARM_REG_CPSR,cpsr);u.reg_write(UC_ARM_REG_PC,0x10000|(1 if cpsr&32 else 0))
 assert enter_counter_udf(u,read) is None
print('Counter UDF native vector, banked state, return, unchanged results and fatal-trap rejection passed')
