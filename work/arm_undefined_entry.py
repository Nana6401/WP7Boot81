"""Architectural UND entry for verified Thumb divide-zero and counter UDFs.

No instruction is skipped and no arithmetic or counter result is supplied. The guest's
undefined-instruction vector must interpret and dispatch the exception.
"""
from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_SPSR,UC_ARM_REG_PC,UC_ARM_REG_LR

def enter_counter_udf(u,read):
 """Deliver Thumb UDF #FA to native UND; never supply a counter value."""
 old=u.reg_read(UC_ARM_REG_CPSR);pc=u.reg_read(UC_ARM_REG_PC)
 if not old&32 or old&((0x3f<<10)|(3<<25)) or old&31==0x1b:return None
 if read(u,pc,2)!=bytes.fromhex('fade'):return None
 sctlr=u.cpr_read(15,0,1,0,0,0,False)
 vector=(0xffff0000 if sctlr&(1<<13) else u.cpr_read(15,0,12,0,0,0,False)&~31)+4
 thumb=bool(sctlr&(1<<30))
 new=(old&~(0x3f|(0x3f<<10)|(3<<25)|(1<<24)|(1<<9)))|0x1b|0x80
 if thumb:new|=32
 if sctlr&(1<<25):new|=1<<9
 u.reg_write(UC_ARM_REG_CPSR,new);u.reg_write(UC_ARM_REG_SPSR,old)
 u.reg_write(UC_ARM_REG_LR,(pc+2)&0xffffffff);u.reg_write(UC_ARM_REG_PC,vector|int(thumb))
 return dict(kind='architectural_undefined_entry',fault_pc=hex(pc),instruction='fade',vector=hex(vector),saved_cpsr=hex(old),undefined_lr=hex((pc+2)&0xffffffff),scope='Native UND dispatch for Windows counter service; no counter result supplied')

CONTEXT=bytes.fromhex('4fea7201981800b9f9de54f78ff6')

def enter_divide_udf(u,point,read):
 old=u.reg_read(UC_ARM_REG_CPSR);pc=u.reg_read(UC_ARM_REG_PC)
 # Exact original instruction plus surrounding branch/divide sequence. Reject
 # IT state, UND recursion, ARM state and unsupported exception endianness.
 if pc!=point or not old&32 or old&((0x3f<<10)|(3<<25)) or old&31==0x1b:return None
 if read(u,point-8,len(CONTEXT))!=CONTEXT:return None
 sctlr=u.cpr_read(15,0,1,0,0,0,False)
 vector=(0xffff0000 if sctlr&(1<<13) else u.cpr_read(15,0,12,0,0,0,False)&~31)+4
 thumb=bool(sctlr&(1<<30))
 # UND entry clears IT/J, uses SCTLR.TE/EE, masks IRQ, and preserves A/F.
 new=(old&~(0x3f|(0x3f<<10)|(3<<25)|(1<<24)|(1<<9)))|0x1b|0x80
 if thumb:new|=32
 if sctlr&(1<<25):new|=1<<9
 u.reg_write(UC_ARM_REG_CPSR,new);u.reg_write(UC_ARM_REG_SPSR,old)
 u.reg_write(UC_ARM_REG_LR,(pc+2)&0xffffffff);u.reg_write(UC_ARM_REG_PC,vector|int(thumb))
 return dict(kind='architectural_undefined_entry',fault_pc=hex(pc),instruction='f9de',vector=hex(vector),saved_cpsr=hex(old),undefined_lr=hex((pc+2)&0xffffffff),scope='Native UND dispatch; no divide result or return address fabricated')
