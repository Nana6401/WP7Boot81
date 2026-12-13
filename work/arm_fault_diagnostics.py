"""Read-only ARMv7 short-descriptor mapping and narrow data-access diagnostics."""
import struct
from unicorn import UcError
from unicorn.arm_const import *
from armv7_mmu import debug_read
REGS=[UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R7,UC_ARM_REG_R8,UC_ARM_REG_R9,UC_ARM_REG_R10,UC_ARM_REG_R11,UC_ARM_REG_R12,UC_ARM_REG_SP,UC_ARM_REG_LR]

def decode_access(u):
 cpsr=u.reg_read(UC_ARM_REG_CPSR);pc=u.reg_read(UC_ARM_REG_PC)
 if not cpsr&32 or cpsr&((0x3f<<10)|(3<<25)):return None
 first=struct.unpack('<H',debug_read(u,pc,2))[0]
 signed=False;exclusive=False
 if first&0xf800==0x4800:
  # T16 LDR literal: Align(PC+4,4) + imm8*4, never writeback.
  address=(((pc+4)&~3)+((first&255)<<2))&0xffffffff
  return dict(pc=hex(pc),instruction=debug_read(u,pc,2).hex(),instruction_size=2,address=hex(address),size=4,write=False,signed=False,exclusive=False,base_register=15,data_register=(first>>8)&7,value=None,literal=True)
 elif first in (0xf8df,0xf85f):
  second=struct.unpack('<H',debug_read(u,pc+2,2))[0];rt=second>>12
  if rt>=13:return None # Literal-to-PC branches and SP loads are not handled.
  address=(((pc+4)&~3)+(second&4095)*(1 if first==0xf8df else -1))&0xffffffff
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=4,write=False,signed=False,exclusive=False,base_register=15,data_register=rt,value=None,literal=True)
 elif first&0xe000==0x6000:
  rn=(first>>3)&7;rt=first&7;size=1 if first&0x1000 else 4
  offset=((first>>6)&31)*size;length=2;write=not bool(first&0x800)
 elif first&0xf000==0x9000:
  rn=13;rt=(first>>8)&7;offset=(first&255)*4;length=2;size=4;write=not bool(first&0x800)
 elif first&0xf000==0x8000:
  rn=(first>>3)&7;rt=first&7;offset=((first>>6)&31)*2;length=2;size=2;write=not bool(first&0x800)
 elif first&0xf000==0x5000:
  operation=(first>>9)&7;rn=(first>>3)&7;rt=first&7
  offset=u.reg_read(REGS[(first>>6)&7]);length=2
  size=[4,2,1,1,4,2,1,2][operation];write=operation<3;signed=operation in (3,7)
 elif first&0xfff0==0xe850:
  second=struct.unpack('<H',debug_read(u,pc+2,2))[0]
  if second&0x0f00!=0x0f00:return None
  rn=first&15;rt=second>>12;offset=(second&255)*4;length=4;size=4;write=False;exclusive=True
  if rn==15 or rt==15:return None
 elif first==0xe9c8 and struct.unpack('<H',debug_read(u,pc+2,2))[0]==0x3202:
  if cpsr&(1<<9):return None
  address=(u.reg_read(UC_ARM_REG_R8)+8)&0xffffffff
  value=struct.pack('<II',u.reg_read(UC_ARM_REG_R3),u.reg_read(UC_ARM_REG_R2))
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=8,alignment=4,write=True,base_register=8,data_registers=[3,2],writeback=False,value=int.from_bytes(value,'little'))
 elif first==0xe8a3 and struct.unpack('<H',debug_read(u,pc+2,2))[0]==0x1002:
  # Observed memset STMIA.W r3!, {r1,r12}; no general multi-transfer claim.
  if cpsr&(1<<9):return None
  address=u.reg_read(UC_ARM_REG_R3)
  value=struct.pack('<II',u.reg_read(UC_ARM_REG_R1),u.reg_read(UC_ARM_REG_R12))
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=8,alignment=4,write=True,base_register=3,data_registers=[1,12],writeback=True,expected_base_after=hex((address+8)&0xffffffff),value=int.from_bytes(value,'little'))
 elif first==0xf983 and struct.unpack('<H',debug_read(u,pc+2,2))[0]==0x030d:
  # Observed VST4.8 {d0[0],d1[0],d2[0],d3[0]},[r3]!.
  if cpsr&(1<<9):return None
  address=u.reg_read(UC_ARM_REG_R3)
  value=bytes(u.reg_read(reg)&255 for reg in (UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3))
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=4,alignment=1,write=True,base_register=3,vector_registers=[0,1,2,3],vector_lane=0,writeback=True,expected_base_after=hex((address+4)&0xffffffff),value=int.from_bytes(value,'little'))
 elif first==0xf903 and struct.unpack('<H',debug_read(u,pc+2,2))[0] in (0x020d,0x070d,0x020f,0x0a0d):
  # Exact memcpy VST1.8 {d0-d3} or {d0},[r3]! with byte alignment.
  if cpsr&(1<<9):return None
  address=u.reg_read(UC_ARM_REG_R3)
  second=struct.unpack('<H',debug_read(u,pc+2,2))[0]
  count={0x070d:1,0x0a0d:2,0x020d:4,0x020f:4}[second];writeback=second!=0x020f
  value=b''.join(u.reg_read(reg).to_bytes(8,'little') for reg in [UC_ARM_REG_D0,UC_ARM_REG_D1,UC_ARM_REG_D2,UC_ARM_REG_D3][:count])
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=8*count,alignment=1,write=True,base_register=3,vector_registers=list(range(count)),writeback=writeback,expected_base_after=hex((address+(8*count if writeback else 0))&0xffffffff),value=int.from_bytes(value,'little'))
 elif first==0xf9a1 and struct.unpack('<H',debug_read(u,pc+2,2))[0]==0x010d:
  if cpsr&(1<<9):return None
  address=u.reg_read(UC_ARM_REG_R1)
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=2,alignment=1,write=False,base_register=1,vector_registers=[0,1],vector_lane=0,writeback=True,expected_base_after=hex((address+2)&0xffffffff),value=None)
 elif first==0xf921 and struct.unpack('<H',debug_read(u,pc+2,2))[0] in (0x020d,0x070d,0x0a0d):
  if cpsr&(1<<9):return None
  address=u.reg_read(UC_ARM_REG_R1)
  count={0x020d:4,0x070d:1,0x0a0d:2}[struct.unpack('<H',debug_read(u,pc+2,2))[0]]
  return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=8*count,alignment=1,write=False,base_register=1,vector_registers=list(range(count)),writeback=True,expected_base_after=hex((address+8*count)&0xffffffff),value=None)
 elif first&0xfff0 in (0xf8c0,0xf8d0,0xf880,0xf890,0xf8a0,0xf8b0,0xf990,0xf9b0):
  second=struct.unpack('<H',debug_read(u,pc+2,2))[0]
  rn=first&15;rt=second>>12;offset=second&4095;length=4
  size,write,signed={0xf8c0:(4,True,False),0xf8d0:(4,False,False),0xf880:(1,True,False),0xf890:(1,False,False),0xf8a0:(2,True,False),0xf8b0:(2,False,False),0xf990:(1,False,True),0xf9b0:(2,False,True)}[first&0xfff0]
  if rn==15 or rt==15:return None
 elif first&0xfff0 in (0xf840,0xf850,0xf800,0xf810,0xf820,0xf830,0xf910,0xf930):
  second=struct.unpack('<H',debug_read(u,pc+2,2))[0]
  if second&0x800:
   # T32 imm8 indexing. W=0 is supported only for ordinary P=1,U=0
   # negative offsets; unprivileged LDRT/STRT aliases stay rejected.
   rn=first&15;rt=second>>12
   writeback=bool(second&0x100)
   if (not writeback and second&0xf00!=0xc00) or rn==15 or rt in (13,15) or rn==rt or cpsr&(1<<9):return None
   size,write,signed={0xf840:(4,True,False),0xf850:(4,False,False),0xf800:(1,True,False),0xf810:(1,False,False),0xf820:(2,True,False),0xf830:(2,False,False),0xf910:(1,False,True),0xf930:(2,False,True)}[first&0xfff0]
   base=u.reg_read(REGS[rn]);delta=(second&255)*(1 if second&0x200 else -1);after=(base+delta)&0xffffffff
   address=after if second&0x400 else base
   return dict(pc=hex(pc),instruction=debug_read(u,pc,4).hex(),instruction_size=4,address=hex(address),size=size,write=write,signed=signed,exclusive=False,base_register=rn,data_register=rt,writeback=writeback,expected_base_after=hex(after if writeback else base),index_mode='pre' if second&0x400 else 'post',value=u.reg_read(REGS[rt])&((1<<(size*8))-1) if write else None)
  if second&0x0fc0:return None # Indexed immediate/writeback forms are separate.
  rn=first&15;rt=second>>12;rm=second&15
  if rn==15 or rt==15 or rm in (13,15):return None
  offset=u.reg_read(REGS[rm])<<((second>>4)&3);length=4
  size,write,signed={0xf840:(4,True,False),0xf850:(4,False,False),0xf800:(1,True,False),0xf810:(1,False,False),0xf820:(2,True,False),0xf830:(2,False,False),0xf910:(1,False,True),0xf930:(2,False,True)}[first&0xfff0]
 else:return None
 address=(u.reg_read(REGS[rn])+offset)&0xffffffff
 return dict(pc=hex(pc),instruction=debug_read(u,pc,length).hex(),instruction_size=length,address=hex(address),size=size,write=write,signed=signed,exclusive=exclusive,base_register=rn,data_register=rt,value=u.reg_read(REGS[rt])&((1<<(size*8))-1) if write else None)

def describe_mapping(u,address,write=False,size=None):
 size=size if size is not None else (4 if write else 1)
 if size not in (1,2,4,8,16,32):raise ValueError('Unsupported diagnostic access size')
 def cp(crn,crm=0,op2=0):return u.cpr_read(15,0,crn,crm,op2,0,False)
 sctlr=cp(1);control=cp(2,0,2);dacr=cp(3)
 out=dict(virtual_address=hex(address),write=write,sctlr=hex(sctlr),ttbcr=hex(control),dacr=hex(dacr),cpsr=hex(u.reg_read(UC_ARM_REG_CPSR)))
 if not sctlr&1:out.update(kind='mmu_disabled',physical_address=hex(address));return out
 if sctlr&(1<<25) or control&(1<<31):out['kind']='unsupported_table_format';return out
 if address<0x02000000 and cp(13):out['kind']='unsupported_fcse';return out
 n=control&7;which=1 if n and address>>(32-n) else 0
 if control&(1<<(5 if which else 4)):out['kind']='walk_disabled';return out
 alignment=14 if which else 14-n;ttbr=cp(2,0,which)&~((1<<alignment)-1)
 entry=ttbr+((address>>20)&((1<<(12 if which else 12-n))-1))*4
 first=struct.unpack('<I',u.mem_read(entry,4))[0]
 out.update(ttbr=hex(ttbr),ttbr_index=which,first_address=hex(entry),first_descriptor=hex(first))
 if first&3==0:out.update(kind='translation',level=1,status=5);return out
 domain=(first>>5)&15;out.update(domain=domain,domain_access=(dacr>>(domain*2))&3)
 if first&3==1:
  second_address=(first&0xfffffc00)+((address>>12)&255)*4
  second=struct.unpack('<I',u.mem_read(second_address,4))[0]
  out.update(second_address=hex(second_address),second_descriptor=hex(second),level=2)
  if second&3==0:out.update(kind='translation',status=7|(domain<<4));return out
  mask=0xffff0000 if second&3==1 else 0xfffff000
  physical=(second&mask)|(address&(~mask&0xffffffff));ap=((second>>4)&3)|((second>>7)&4)
 elif first&3==2 and not first&(1<<18):
  out['level']=1;physical=(first&0xfff00000)|(address&0xfffff);ap=((first>>10)&3)|((first>>13)&4)
 else:out['kind']='unsupported_descriptor';return out
 span=min(size,4096-(address&4095))
 out.update(physical_address=hex(physical),ap=ap,access_flag_enabled=bool(sctlr&(1<<29)),hardware_access_flag=bool(sctlr&(1<<17)),mapping_span_bytes=span,physical_backed=any(a<=physical and physical+span-1<=b for a,b,p in u.mem_regions()))
 if out['domain_access'] in (0,2):out['kind']='domain';return out
 if out['domain_access']==1:
  if sctlr&(1<<29) and not ap&1:out['kind']='access_flag';return out
  privileged=u.reg_read(UC_ARM_REG_CPSR)&31!=0x10
  read_ok=(ap!=0 and ap!=4) if privileged else ap in (2,3,6,7)
  write_ok=ap in (1,2,3) if privileged else ap==3
  if not (write_ok if write else read_ok):out['kind']='permission';return out
 out['kind']='valid_translation' if out['physical_backed'] else 'physical_unbacked'
 if out['kind']=='valid_translation':
  # Debugger preview only: uc_mem_read does not execute guest memory hooks.
  # Keep it bounded and never allocate backing or repair the translation.
  out['preview_bytes']=min(size,8,4096-(address&4095))
  out['preview_hex']=bytes(u.mem_read(physical,out['preview_bytes'])).hex()
 return out

def diagnose_access(u,number):
 out=dict(exception=number,pc=hex(u.reg_read(UC_ARM_REG_PC)))
 if number==3:
  # A prefetch abort may have no readable opcode. Walk the faulting PC directly;
  # this records translation state only, not complete execute/XN permissions.
  from arm_prefetch_access import prefetch_access
  out['access']=prefetch_access(u)
  fetch=int(out['pc'],16)+(2 if out['access'].get('cross_page_thumb32') else 0)
  out['mapping']=describe_mapping(u,fetch);out['execute_permissions_evaluated']=False
  return out
 try:access=decode_access(u)
 except (ValueError,UcError) as error:
  out['instruction_read_error']=str(error);out['access']=None
  out['pc_mapping']=describe_mapping(u,int(out['pc'],16));return out
 if access:
  out['access']=access;out['mapping']=describe_mapping(u,int(access['address'],16),access['write'],access['size'])
  if access.get('exclusive') and int(access['address'],16)&(access['size']-1):out.update(architectural_fault_kind='alignment',alignment_precedes_translation=True)
 else:
  out['access']=None
  try:out['instruction']=debug_read(u,u.reg_read(UC_ARM_REG_PC),4).hex()
  except (ValueError,UcError) as error:out['instruction_read_error']=str(error)
 return out
