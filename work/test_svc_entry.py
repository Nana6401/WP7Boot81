"""Native user SVC -> real guest handler -> native exception return."""
import sys,json
from pathlib import Path
sys.path[:0]=['work','work/analysis-deps']
from unicorn import *
from unicorn.arm_const import *
from arm_svc_entry import enter_svc
cases=[]
for user_thumb in (False,True):
 for vector_thumb in (False,True):
  for high in (False,True):
   for abort_mask in (False,True):
    u=Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8);u.mem_map(0x10000,0x20000)
    base=0xffff0000 if high else 0x20000
    if high:u.mem_map(base,4096)
    handler=bytes.fromhex('0130def3008f') if vector_thumb else bytes.fromhex('010080e20ef0b0e1')
    u.mem_write(base+8,handler);u.cpr_write(15,0,12,0,0,0,False,0x20000)
    ctl=u.cpr_read(15,0,1,0,0,0,False);ctl=(ctl&~((1<<30)|(1<<13)))|(int(vector_thumb)<<30)|(int(high)<<13);u.cpr_write(15,0,1,0,0,0,False,ctl)
    u.reg_write(UC_ARM_REG_CPSR,0x13);u.reg_write(UC_ARM_REG_SP,0x2f000)
    u.reg_write(UC_ARM_REG_CPSR,0x60000050|(int(user_thumb)<<5)|(int(abort_mask)<<8));u.reg_write(UC_ARM_REG_SP,0x1f000);u.reg_write(UC_ARM_REG_LR,0x10800|int(user_thumb));u.reg_write(UC_ARM_REG_R0,41)
    code=bytes.fromhex('00df7047') if user_thumb else bytes.fromhex('000000ef1eff2fe1');u.mem_write(0x10000,code);events=[];old_cpsr=u.reg_read(UC_ARM_REG_CPSR)
    def intr(uc,n,data):
     event=enter_svc(uc,n);assert event and event['return_pc']==hex(0x10000+(2 if user_thumb else 4))
     assert uc.reg_read(UC_ARM_REG_CPSR)&31==0x13 and bool(uc.reg_read(UC_ARM_REG_CPSR)&0x100)==abort_mask
     assert uc.reg_read(UC_ARM_REG_SP)==0x2f000 and uc.reg_read(UC_ARM_REG_SPSR)==old_cpsr;events.append(event)
    u.hook_add(UC_HOOK_INTR,intr);u.emu_start(0x10000|int(user_thumb),0x10800,count=8)
    assert len(events)==1 and u.reg_read(UC_ARM_REG_PC)==0x10800 and u.reg_read(UC_ARM_REG_R0)==42
    assert u.reg_read(UC_ARM_REG_SP)==0x1f000 and u.reg_read(UC_ARM_REG_LR)==0x10800|int(user_thumb)
    assert u.reg_read(UC_ARM_REG_CPSR)==old_cpsr
    cases.append(dict(user_thumb=user_thumb,vector_thumb=vector_thumb,high_vectors=high,abort_mask=abort_mask,native_svc_and_return=True))
Path('outputs/verification/user-svc-entry-20261207.json').write_text(json.dumps(dict(passed=True,cases=cases),indent=2))
print('PASS:16 native user SVC/guest-handler/exception returns, ARM/Thumb and high/low vectors; banked SP/LR, CPSR and A-mask verified')
