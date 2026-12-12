"""Single-vCPU broadcast-to-local TLBI adapter for verified Thumb MCR encodings.
Uses the CPU's local CP15 maintenance helper; no PTE edits or feature-ID spoofing.
"""
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import *
REGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12,UC_ARM_REG_SP,UC_ARM_REG_LR]
def scan_sites(pe):
 sites=[]
 for section in pe.sections:
  if not section.Characteristics&0x20000000:continue
  b=section.get_data()
  for i in range(0,len(b)-3,2):
   x=b[i:i+4]
   if x[:2]==b'\x08\xee' and x[2]&31==0x13 and x[2]>>5<=3 and x[3]&15==15 and x[3]>>4<15:
    sites.append(dict(rva=section.VirtualAddress+i,original=x.hex(),opcode2=x[2]>>5,rt=x[3]>>4))
 return sites
def install_sites(u,base,sites,read,records,module='fixture'):
 for site in sites:
  address=base+site['rva'];record=dict(module=module,rva=hex(site['rva']),original=site['original'],opcode2=site['opcode2'],rt=site['rt'],executions=0,scope='Single emulated CPU: corresponding local CP15 operation, no broadcast coherence claim');records.append(record)
  def local_tlbi(uc,pc,size,data):
   site,record=data;cpsr=uc.reg_read(UC_ARM_REG_CPSR)
   if size!=4 or not cpsr&32:return
   if read(uc,pc,4).hex()!=site['original']:return
   if cpsr&((0x3f<<10)|(3<<25)):raise RuntimeError('Predicated TLBI requires a separate condition-state audit')
   operand=uc.reg_read(REGS[site['rt']]);uc.cpr_write(15,0,8,7,site['opcode2'],0,False,operand)
   record['executions']+=1;record['last_operand']=hex(operand);uc.reg_write(UC_ARM_REG_PC,(pc+4)|1)
  u.hook_add(UC_HOOK_CODE,local_tlbi,(site,record),begin=address,end=address)
