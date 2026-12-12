"""ARMv7 user SVC exception entry; the guest kernel performs the system call.

Unicorn EXCP_SWI reports PC after the instruction. Save that address in LR_svc,
save CPSR in SPSR_svc, enter SVC with I masked and use VBAR/high vectors+8.
TE/EE select exception instruction/data state. No syscall result is supplied.
Reference: ARM DDI0406 ARMv7-A/R exception entry; QEMU target-arm/helper.c EXCP_SWI.
"""
import struct
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SPSR,UC_ARM_REG_LR,UC_ARM_REG_SP
from armv7_mmu import debug_read
def enter_svc(u,number=2):
 old=u.reg_read(UC_ARM_REG_CPSR);after=u.reg_read(UC_ARM_REG_PC)
 if number!=2 or old&31!=0x10 or old&(1<<24) or old&((0x3f<<10)|(3<<25)):return None
 length=2 if old&32 else 4;pc=(after-length)&0xffffffff;raw=debug_read(u,pc,length)
 instruction=int.from_bytes(raw,'little')
 if length==2:
  if instruction&0xff00!=0xdf00:return None
  immediate=instruction&255
 else:
  if instruction&0x0f000000!=0x0f000000 or instruction>>28==15:return None
  immediate=instruction&0xffffff
 ctl=u.cpr_read(15,0,1,0,0,0,False);thumb=bool(ctl&(1<<30))
 vector=(0xffff0000 if ctl&(1<<13) else u.cpr_read(15,0,12,0,0,0,False)&~31)+8
 new=(old&~(0x3f|(0x3f<<10)|(3<<25)|(1<<24)|(1<<9)))|0x13|0x80
 if thumb:new|=32
 if ctl&(1<<25):new|=1<<9
 user_sp=u.reg_read(UC_ARM_REG_SP)
 u.reg_write(UC_ARM_REG_CPSR,new);u.reg_write(UC_ARM_REG_SPSR,old);u.reg_write(UC_ARM_REG_LR,after);u.reg_write(UC_ARM_REG_PC,vector|int(thumb))
 return dict(exception=2,instruction=raw.hex(),immediate=immediate,svc_pc=hex(pc),return_pc=hex(after),saved_cpsr=hex(old),svc_cpsr=hex(new),vector=hex(vector),user_sp=hex(user_sp),svc_sp=hex(u.reg_read(UC_ARM_REG_SP)),scope='Architectural user SVC delivery; original guest kernel handles the request; no result, page table or user memory fabricated')
