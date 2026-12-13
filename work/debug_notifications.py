"""Bounded offline invalid-trap adapter: symbol notices and native UDF entry."""
import importlib,arm_undefined_entry
importlib.reload(arm_undefined_entry)
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_R2,UC_ARM_REG_R12,UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_R1
SIGNATURE=bytes.fromhex('9446fddefede7047')
PRINT_SIGNATURE=bytes.fromhex('13460a46018840684ff0010cfddefede7047')
def handle_symbol_notification(u,point,read):
 event=arm_undefined_entry.enter_counter_udf(u,read)
 if event is not None:return event
 pc=u.reg_read(UC_ARM_REG_PC);cpsr=u.reg_read(UC_ARM_REG_CPSR)
 if pc==point-0x1c and cpsr&32 and not cpsr&((0x3f<<10)|(3<<25)):
  if u.reg_read(UC_ARM_REG_R12)!=1 or read(u,point-0x28,len(PRINT_SIGNATURE))!=PRINT_SIGNATURE:return None
  length=u.reg_read(UC_ARM_REG_R1)
  if length>512:return None
  message=read(u,u.reg_read(UC_ARM_REG_R0),length).decode('utf-8',errors='replace')
  # Complete only this verified debug-output service. Normal native caller and
  # worker cleanup instructions execute; breakpoints/bugchecks remain stops.
  u.reg_write(UC_ARM_REG_R0,0);u.reg_write(UC_ARM_REG_PC,(pc+4)|1)
  return dict(kind='debug_print',pc=hex(pc),caller=hex(u.reg_read(UC_ARM_REG_LR)),service=1,length=length,message=message,status=0,action='Bounded host debug output delivered; native BX LR and caller cleanup follow')
 # Retain the existing live invalid-hook entry point. This event is explicitly
 # architectural UND delivery, not a consumed debugger notification.
 udf_point=point-0x21548+0x4cd304
 if pc==udf_point:return arm_undefined_entry.enter_divide_udf(u,udf_point,read)
 if pc!=point+2 or not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)):return None
 if read(u,point,8)!=SIGNATURE:return None
 service=u.reg_read(UC_ARM_REG_R2)
 if service not in (3,4) or u.reg_read(UC_ARM_REG_R12)!=service:return None
 # Skip only UDF + trap and execute the donor BX LR normally. No status fabricated.
 u.reg_write(UC_ARM_REG_PC,(point+6)|1)
 return dict(pc=hex(pc),caller=hex(u.reg_read(UC_ARM_REG_LR)),service=service,action='No host debugger: symbol load/unload notification consumed; native BX LR follows')
