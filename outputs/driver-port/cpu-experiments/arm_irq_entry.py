"""Bounded ARMv7-A IRQ exception-entry adapter for offline single-CPU emulation."""
from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_SPSR,UC_ARM_REG_PC,UC_ARM_REG_LR
def enter_irq(u):
 old=u.reg_read(UC_ARM_REG_CPSR)
 if old&0x80:return None
 pc=u.reg_read(UC_ARM_REG_PC);sctlr=u.cpr_read(15,0,1,0,0,0,False)
 vector=(0xffff0000 if sctlr&(1<<13) else u.cpr_read(15,0,12,0,0,0,False)&~31)+0x18
 thumb=bool(sctlr&(1<<30))
 new=(old&~(0x3f|(0x3f<<10)|(3<<25)|(1<<24)|(1<<9)))|0x12|0x80|0x100
 if thumb:new|=0x20
 if sctlr&(1<<25):new|=1<<9
 u.reg_write(UC_ARM_REG_CPSR,new);u.reg_write(UC_ARM_REG_SPSR,old);u.reg_write(UC_ARM_REG_LR,(pc+4)&0xffffffff);u.reg_write(UC_ARM_REG_PC,vector|int(thumb))
 return dict(interrupted_pc=hex(pc),saved_cpsr=hex(old),irq_cpsr=hex(new),vector=hex(vector),thumb_vector=thumb,irq_lr=hex((pc+4)&0xffffffff))
