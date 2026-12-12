"""Verified unpredicated Thumb YIELD: scheduling hint on one offline vCPU."""
from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_PC
def consume_yield(u,address,size,read):
 cpsr=u.reg_read(UC_ARM_REG_CPSR)
 if size!=2 or not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)):return False
 if read(u,address,2)!=bytes.fromhex('10bf'):return False
 u.reg_write(UC_ARM_REG_PC,(address+2)|1)
 return True
